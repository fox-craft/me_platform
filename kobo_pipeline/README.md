# kobo_pipeline

Moves KoboToolbox survey data into the M&E framework (the backend's corev2 tables in the
Postgres `public` schema):

1. **dump** — for each project with Kobo-configured ProjectKpis, download every submission of
   each asset and store it as one `data_log` row per asset. All of a project's assets are
   downloaded first and written in one transaction, so a project gets a complete dump or none.
2. **extract** — for each ProjectKpi, read its block from the project's latest dump, compute
   KPI values per period × admin area × disaggregate (pandas), add progress/variance/onTrack
   from `kpi_target_baseline`, and write everything to `kpi_outcome` as `UNVERIFIED`
   in one transaction.

Reruns are safe: earlier *unverified pipeline* outcomes of a ProjectKpi are replaced; cells
that already hold a verified or manually entered outcome are skipped.

## Setup

```bash
cd kobo_pipeline
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env   # PG_DSN, KOBO_TOKEN, KOBO_SERVER
```

The backend must have created the corev2 tables (start it once).

## Run

```bash
.venv/bin/python -m kobo_pipeline dump                      # all projects
.venv/bin/python -m kobo_pipeline extract --dry-run         # compute and print, write nothing
.venv/bin/python -m kobo_pipeline extract --csv out.csv     # also save the outcomes DataFrame
.venv/bin/python -m kobo_pipeline run --project NEXTGEN    # dump + extract + geom, one project
.venv/bin/python -m pytest -q                               # unit tests
```

### Synthetic data (no Kobo needed)

`python -m kobo_pipeline demo` generates a deployment's demo performance data from the framework the backend seeded
(projects, ProjectKpis, countries), then runs the pipeline on it as on real data:

1. `synth` (`synth.py`): one `data_log` per project asset with synthetic submissions laid out as the ProjectKpis read
   them. Each submission answers the question **`kpi` with the code of the KPI it reports on** (one KPI per submission), fills
   only that KPI's block (block key, value question) and the consent, `adm0` / `adm_region` / `adm1` / `adm2`, sex and
   location (`loc_gps`, `_geolocation`) questions, in a quarter the project is active and one of its countries. Targets
   and baselines are written for each total (admin 1 area, quarter) the data produces, about 60% of them reachable.
2. `geom`: explodes the dumps into `submission` rows (the one KPI from the `kpi` answer, admin areas, point).
3. `extract`: the outcomes; a source skips submissions whose `kpi` answer names another KPI.
4. The outcomes of years before `--verify-before` (default: the current year) are marked VERIFIED, the rest stay new.

```bash
.venv/bin/python -m kobo_pipeline demo                            # all projects, 2023 to today
.venv/bin/python -m kobo_pipeline demo --project NEXTGEN --scale 0.3
.venv/bin/python -m kobo_pipeline synth --dry-run                 # only generate and report
.venv/bin/python scripts/synth_data_log.py --project NEXTGEN      # the same `synth` from a checkout
```
Options: `--from` / `--to` years (2023 / 2026), `--until` date (today), `--seed`, `--scale` (volume), `--verify-before`
(0 = leave everything new). Re-running replaces the synthetic data (auditor `synth`) of the selected projects, nothing
else. `dump` skips ProjectKpis whose `dataSourceConfig.type` is `synthetic`; the seeded ones are, until a real Kobo asset
replaces them. A submission names its KPI with the question `kpi` (or the ProjectKpi's `dataSourceConfig.kpiQuestion`); its answer is the KPI's code unless `dataSourceConfig.kpiValue` says otherwise.

### Submissions and geometry

`extract_geom.py` (the `geom` command, also run by `run_pipeline.sh`) explodes the newest dump of
each project asset into one `submission` row per submission, which the backend serves to the map
(`/v2/submissions/tiles|geojson`) and which the platform filters apply to. A row holds the dump
(`dataset_id`), `submission_id` (Kobo `_id`, else `_uuid`) and `submission_uuid`, `submission_time`,
project and program, `kpi_id`, `admin0_en` / `region` / `admin1_en` / `admin2_en` and a `geom` point.

- **kpi_id**: the one KPI the submission reports on. The survey administrator selects it, like the
  program and project: the answer of the KPI question (`dataSourceConfig.kpiQuestion` of a ProjectKpi,
  else a question called `kpi`, `kpi_code`, `selected_kpi`, `reporting_kpi` or ending `_kpi`) is matched
  to the code or id of the asset's KPIs. With no such answer, the KPI whose block the submission
  answered is used when that is exactly one; otherwise `kpi_id` is NULL.
- **admin areas**: the questions named by the ProjectKpis' `adminMappings` (`admin0_en`, `region`,
  `admin1_en` and, new, `admin2_en`), with `choiceLabels` applied. A level nobody maps falls back to
  a question called `adm0` / `adm1` / `adm2` (or ending `_adm1`, as in `adm/adm_adm1`).
- **geom**: the first geopoint answer in the `location` group, else Kobo's `_geolocation`; NULL
  when there is none (the row is still stored).

Rows of the dump's earlier run and of older dumps of the asset are replaced, in one transaction.
By default dumps that already have rows are skipped, so it is safe after every dump. The backend must
have created the `submission` table (start it once).

```bash
.venv/bin/python -m kobo_pipeline geom [--project CODE] [--dry-run]
.venv/bin/python -m kobo_pipeline.extract_geom --dataset <data_log id>   # one dump, e.g. right after a dump
.venv/bin/python -m kobo_pipeline.extract_geom --project NEXTGEN --all  # rebuild
.venv/bin/python scripts/extract_geom.py --dry-run                       # same script from a checkout
```

`data_log.geom` is no longer written (the backend dropped the column from its entity; an existing
column is harmless and can be dropped by hand).

Exit code is 1 when any project (dump), ProjectKpi (extract) or dump (geom) failed; the others still run.

## What a ProjectKpi must configure

| Field | Meaning |
|---|---|
| `assetUid` | Kobo asset (the project survey) |
| `blockKey` | the survey group or repeat group holding this KPI's questions. A plain group counts once per submission in which any of its questions was answered; a repeat group counts once per instance |
| `valueQuestion` | answer to aggregate; empty for `COUNT` / `DISTINCT_COUNT` |
| `disaggregatorConfig.disaggregatorMappings` | `{"sex": "rsp_sex"}` → a total row (`{}`) plus one row per answer (`{"sex": "female"}`) |
| `disaggregatorConfig.adminMappings` | `admin0_en` / `region` / `admin1_en` → question; outcomes are produced at this level only |
| `disaggregatorConfig.filterMappings` | `{"consent": "yes"}`: rows whose answer lacks the value are skipped (select_multiple aware) |
| `disaggregatorConfig.aggregateMethod` | overrides the KPI's aggregation method |

A KPI can carry the same `disaggregatorConfig` (disaggregators, admin and filter mappings; its `aggregateMethod` is not used) as an institution-level default. A ProjectKpi with `inherit_disaggregator_config` (the default for new ones) uses its KPI's, and the pipeline reads that instead of the ProjectKpi's own; with it off, the ProjectKpi's own applies.

Question keys match by full path (`adm/adm0`) or bare name (`adm0`), preferring the block.

`disaggregatorConfig.adminMappings` may also map `admin2_en` (used for the submissions' admin 2 only; outcomes stay at the finest of the three levels above).

Optional `dataSourceConfig` keys: `server` (Kobo URL, else `KOBO_SERVER`), `dateQuestion`
(default `_submission_time`), `periodLevel` (`year` | `quarter` default | `month`),
`distinctKey` (default `_uuid`), `weightQuestion` (WEIGHTED_AVERAGE), `denominatorQuestion`
(RATIO), `positiveValues` (PERCENTAGE, default yes/true/1/y), `choiceLabels`
(`{"adm0": {"NGA": "Nigeria"}}`, applied to admin and disaggregate answers).

## Aggregation

COUNT rows · DISTINCT_COUNT distinct `distinctKey` · SUM · AVERAGE · WEIGHTED_AVERAGE (mean
without `weightQuestion`) · PERCENTAGE share of positive answers × 100 · RATIO Σvalue/Σdenominator
(mean without `denominatorQuestion`) · LATEST value of the most recent row.
Trends use the same rules as the backend's `TrendCalculator`.

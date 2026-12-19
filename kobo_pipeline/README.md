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

Reruns are safe: earlier *unverified pipeline* outcomes of an indicator are replaced; cells that already hold a
verified, flagged or manually entered outcome are skipped. When the data now gives another value for a verified or
flagged outcome, the new one is noted on it (`pending_value`, shown in the admin outcomes table); rejecting the
outcome lets the next run write the new value for review. A rejected outcome stays away while the data still gives
the rejected value. An **indicator** is the ProjectKpis of one KPI, programme and project: if any of them fails, the
indicator's earlier outcomes are left as they are.

## Superseded data logs

Every dump holds all of a form's submissions (so edits and deletions made in KoboToolbox are picked up), and a newer
dump replaces the earlier ones. `prune`, the last step of `run` and `run_pipeline.sh`, **permanently deletes** the
superseded ones. It keeps the newest dump of each project and form, everything uploaded through the API, and any
older dump something still points into: a live outcome, what an outcome was counted from (`outcome_lineage`), or a
map point. A verified outcome therefore keeps its dump until it is rejected.

```bash
.venv/bin/python -m kobo_pipeline prune --dry-run     # how many would go, how many are still referred to
.venv/bin/python -m kobo_pipeline prune [--project CODE]
```

## Kobo credentials

`dump` needs `KOBO_TOKEN`: the API token of a KoboToolbox user who can see the projects' forms (a KPI superuser sees
every form; the platform's access sync removes a normal user's access to forms of projects they are not in, so use a
dedicated account). Without a token FormBuilder answers 404 for private forms, so `dump` stops with "KOBO_TOKEN is not
set" instead (`KOBO_ALLOW_ANONYMOUS=true` for a server of public forms). Each run logs whose token it is and whether it
is a superuser, and a refused token is reported as such. The container reads `.env` when it is created:
`docker compose up -d --force-recreate kobo_pipeline` after a change.

## Mapping rules (`project_kpi.mapping`)

A ProjectKpi has either the single-block settings below (`blockKey`, ...) or a **mapping document**, edited under
"Mapping rules" in the indicator dialog. The format is documented at the top of `mapping.py`; the API checks the same
rules (`MappingValidator.java`: change them together). `engine.py` computes it:

`units → filter → identify → combine sources → deduplicate → break down → calculate`

| Part | Behaviour |
|---|---|
| `unit` | the whole submission, or each entry of a repeat (full path), which also sees its parents' answers. Fields of other repeats are refused, as is summing or averaging a parent's value per entry |
| `filters` | `all` / `any` groups, nested; `{"repeat": path, "where": group}` matches when some entry does |
| `measure` | count, distinct_count, sum, average, weighted_average, percentage, ratio, latest. `-97/-98/-99` are left out of numbers. Averages, percentages and ratios store `numerator` and `denominator` |
| identity | keys tried in order, the first with every field filled. Cleaners: `text` (case, accents, punctuation, spaces), `code`, `phone` (country dialling code from the country answer), `id_or_phone`. Keys with the same cleaners compare with each other. Different keys are never matched to each other |
| `scope` | what "distinct" covers: submission, quarter, year, project. Each identity counts once, in the period and place of its **first** record, so rows of a window add up. A late record can move it. For a KPI whose method is LATEST, the period must equal the scope (quarter or year) |
| `dimensions` | `person` attributes take the identity's first filled answer in the window; `record` attributes count an identity once per value (they can add up to more than the total). `values`, `bands`, `missing`, `multiple: split` |
| `combinations` | the crosses to produce, e.g. sex × age_band (the dashboards' filters need the exact combination) |
| `geography` | country codes (ISO 2 or 3 letters) and spellings become the platform's names; the region follows (`geo.py` mirrors the frontend's `africa.ts`). `labels` gives names for the codes a select question stores (`{"admin1": {"kaduna": "Kaduna"}}`; the editor fills them from the form's choices). A form with no country question gets `defaultCountry`, else the project's country when it works in exactly one |

Several sources of one indicator (another form, or paper data in another asset) are pooled before anything is
counted; they must share the measure, identity cleaners, scope, period, dimensions and location levels.
A mapped date or value question that no record answers fails the indicator (the form probably changed). Each run logs,
per indicator, how many units were filtered out, undated, missing an identity, duplicates, and so on.

What each outcome counted is stored in `outcome_lineage` (the drill-down reads it). For distinct counts,
`PIPELINE_IDENTITY_SECRET` adds a keyed hash of each identity; without it nothing about identities is stored. Treat
the hashes as personal data and keep the secret stable.

```bash
.venv/bin/python -m kobo_pipeline preview --project CODE [--kpi PR6]            # latest dumps; writes nothing
.venv/bin/python -m kobo_pipeline preview --mapping m.json --submissions s.json  # offline
```

## Shared forms (routing)

A project's link to a form can say which submissions are its own (project page → Forms; `project_form.routing`,
e.g. `{"field": "evt/evt_project", "values": ["aid_i_moz"]}`). `dump` stores only those, and logs submissions no
project takes. Once any project routes a form, a project without a rule on it is refused. A routing question no
submission answers fails that project's dump. Routing does not restrict access in the FormBuilder, and dumps stored
before a rule was set still hold everything.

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

Exit code is 1 when any project (dump), indicator (extract) or dump (geom) failed; the others still run.
`run_pipeline.sh` runs all three stages even when an earlier one reports failures.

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

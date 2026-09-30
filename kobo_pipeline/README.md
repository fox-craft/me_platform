# kobo_pipeline

Moves KoboToolbox survey data into the M&E framework (the backend's corev2 tables in the
Postgres `me` schema):

1. **dump** — for each project with Kobo-configured ProjectKpis, download every submission of
   each asset and store it as one `me.data_log` row per asset. All of a project's assets are
   downloaded first and written in one transaction, so a project gets a complete dump or none.
2. **extract** — for each ProjectKpi, read its block from the project's latest dump, compute
   KPI values per period × admin area × disaggregate (pandas), add progress/variance/onTrack
   from `me.kpi_target_baseline`, and write everything to `me.kpi_outcome` as `UNVERIFIED`
   in one transaction.

Reruns are safe: earlier *unverified pipeline* outcomes of a ProjectKpi are replaced; cells
that already hold a verified or manually entered outcome are skipped.
Successful extractions with no qualifying submissions also clear earlier unverified
pipeline outcomes. Missing dumps or failed sources preserve the group's earlier output.

## Setup

```bash
cd kobo_pipeline
python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env   # PG_DSN, KOBO_TOKEN, KOBO_SERVER
```

The backend must have created the `me` schema (start it once).

## Run

```bash
.venv/bin/python -m kobo_pipeline dump                      # all projects
.venv/bin/python -m kobo_pipeline extract --dry-run         # compute and print, write nothing
.venv/bin/python -m kobo_pipeline extract --csv out.csv     # also save the outcomes DataFrame
.venv/bin/python -m kobo_pipeline run --project PROSSIVA    # dump + extract, one project
.venv/bin/python -m pytest -q                               # unit tests
```

### Synthetic data (no Kobo needed)

`scripts/synth_data_log.py` is a standalone script (psycopg + `PG_DSN` only). It writes
synthetic submissions to `me.data_log`, one row per project asset, using the data ingester's
survey sample data. About `--total` submissions (default 2000) are written per run, each with a
geopoint scattered across Africa. Run `extract` afterwards as usual.

```bash
.venv/bin/python scripts/synth_data_log.py --dry-run                 # generate and report only
.venv/bin/python scripts/synth_data_log.py --project PROSSIVA --from 2022 --to 2025 --total 2000
.venv/bin/python scripts/synth_data_log.py --wipe                    # soft delete all synthetic dumps
```

### Geometry

`scripts/extract_geom.py` (standalone, psycopg + `PG_DSN`) sets `me.data_log.geom`. Each dump
gets a MultiPoint (SRID 4326) with one point per submission. The point comes from the geopoint
in the `location` group, falling back to `_geolocation`. By default it only fills rows whose
`geom` is NULL, so it can run after every dump.

```bash
.venv/bin/python scripts/extract_geom.py --dry-run
.venv/bin/python scripts/extract_geom.py --dataset <data_log id>     # one dump
.venv/bin/python scripts/extract_geom.py --project PROSSIVA --all    # recompute
```

Exit code is 1 when any project (dump) or ProjectKpi (extract) failed; the others still run.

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

Question keys match by full path (`adm/adm0`) or bare name (`adm0`), preferring the block.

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

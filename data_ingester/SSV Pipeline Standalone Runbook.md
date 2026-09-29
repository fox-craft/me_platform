# SSV Pipeline Standalone Runbook

2026-09-18 · @Someone

This runbook is for `ssv-pipeline-standalone.zip` — a self-contained copy of the SSV Warehouse backend that runs the full survey-to-KPI pipeline (stages 1–7) from a fresh PostgreSQL database. It needs no KoboToolbox account, no network access, and no dependency on the original `monitoring-and-evaluation` repository — it can be unzipped and run anywhere Python and PostgreSQL are available. It has no dashboard or API UI; stage 7 is verified with SQL instead of a browser (see below).

## Setup

Needs PostgreSQL (reachable locally, with its `psql` client on `PATH`) and Python 3.11+.

```bash
unzip ssv-pipeline-standalone.zip
cd ssv-pipeline-standalone

createdb ssv_pipeline_demo
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'

export PG_DSN=postgresql://localhost/ssv_pipeline_demo
export PY=.venv/bin/python
```

That's the whole setup — no `KOBO_TOKEN`, no tunnel, no API key. `.env.example` in the package lists every environment variable the scripts read, including the live-Kobo ones you won't need here.

## Running the pipeline, stage by stage

Run each stage as its own command, in order, and check what it actually did with the queries below each one before moving on. This is the only supported way to run this package — there is no single all-in-one command documented here, on purpose: seeing each stage's real output is the point of a demo runbook.

The first four rows (Stage 0) aren't optional or skippable — they create the schema and load the reference data every later stage depends on. Skip straight to `make synth` without them and you'll hit `psycopg.errors.UndefinedTable: relation "org.program" does not exist`, because the `org` schema `synth` writes into doesn't exist yet.

| Stage | Command | Direct equivalent |
| --- | --- | --- |
| Stage 0a — Schema | `make migrate` | applies `db/migrations/*.sql` in order via `psql` |
| Stage 0b — Reference data | `make seed` | `psql "$PG_DSN" -f seed/load_reference.sql` |
| Stage 0c — Access fixtures | `make seed-access` | `psql "$PG_DSN" -f seed/access/seed.sql` |
| Stage 0d — Publications corpus | `make seed-publications` | `psql "$PG_DSN" -f seed/publications/load_synthetic.sql` |
| Stages 1–2 (synthetic) | `make synth` | `$PY -m me_platform.synth.surveys && $PY -m me_platform.synth.registers` |
| Stage 2 promotion / stage 3 | `make ingest` | `$PY -m me_platform ingest` |
| Stage 5 | `make quality` | `$PY -m me_platform.quality.run` |
| (before stage 6) | `make demo-targets` | `$PY -m me_platform.synth.demo_targets` |
| Stage 6 | `make engine PERIOD=2025` | `$PY -m me_platform.engine.run --period 2025` (omit `PERIOD` for all periods) |
| Stage 6 drill-down | `make contributions PERIOD=2025` | `$PY -m me_platform.engine.contributions --period 2025` |
| Stage 6 budget card | `make snapshot PERIOD=2025` | `$PY -m me_platform.engine.snapshot --period 2025` |
| Verify | `make test` | `$PY -m pytest -q tests` |

For stages 1–2, run just `make synth` — that's the one command from the table above, not two separate ones. The "direct equivalent" column shows what `make synth` does internally (it calls `surveys.py` then `registers.py` in sequence); that's shown for reference, not as extra steps you need to run yourself.

Run them in this order — each stage's output is the next one's input, so running `engine` before `synth`/`ingest` just computes over an empty or stale warehouse. `demo-targets` specifically has to land after `ingest` and before `engine`: it reads picked programme/project targets from `ssv.kpi_dashboard`, which `ingest` populates and `engine` then reads target rows from.

A typical session: run one stage, run its "what to check" query below, then move to the next. If you need to start over from a clean database, `make demo-reset` is the one exception to running stages individually — it drops and recreates the database, then runs the entire chain (every stage above, in order, ending with `make test`) automatically in one command. Use it to reset to a known-good state; use the stage-by-stage commands below when you actually want to see what each stage does.

## Stages 1–2 — stood in for

```bash
make synth
```

This package never touches KoboToolbox. `make synth` runs `me_platform/synth/surveys.py`, which generates a seeded, already-Kobo-shaped dataset and writes it directly into `kobo.submission`, as if it had already been synced: 4 programs × 4–5 projects, 2020–2024, roughly 150–400 submissions per project-year (\~16,000 total). \~6% of each program's respondents are deliberately placed in two projects of that program, so stage 6's reconciliation has something real to demonstrate.

**Expected output** (a per-project line, then a total, then the register feeds):

```
DEX-01: 1497 submissions (2020-2024)
...
TOTAL: 16372 synthetic submissions across 18 projects, 4 programs
student                   106 rows
training_attendance      1698 rows
...
```

The per-project counts and date ranges will match exactly, run to run, because the generator is seeded — note that every project's range tops out at **2024**, never 2025; that matters later, at stage 6.

**What to check:**

```sql
SELECT count(*) FROM kobo.submission;                                    -- ~16,000
SELECT asset_uid, count(*) FROM kobo.submission GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
```

Re-running `make demo-reset` reproduces the identical counts — the seed is fixed. If you need to demonstrate the *real* Kobo hop instead of this stand-in, the scripts for it (`me_platform/ingest/kobo/sync.py`, `push.py`, `submit.py`) are present and functional in this package; they're just not what `make demo` calls. Point them at a real account per `.env.example`.

## Ingest — promotes stage 2, populates stage 3

```bash
make ingest
```

**Expected output:**

```
kobo inbox: promoted 0
kobo attachments: indexed 0
feed:student                   106 rows
feed:training_attendance      1698 rows
...
```

`kobo inbox: promoted 0` and `kobo attachments: indexed 0` are zero because `kobo.inbox` and attachment indexing are specifically for the *push* channel (a real Kobo REST Service posting submissions live) — but `make synth` wrote your submissions directly into `kobo.submission`, bypassing the inbox entirely. There's nothing sitting in the inbox to promote, so 0 is the correct, healthy number here, not a sign anything failed.

The `feed:*` lines are the real work of this step: `me_platform.ingest.feeds.registers` reads the CSV files `make synth` wrote into `seed/registers/` and loads them through the register connectors into the `feed.*` schema — and the row counts should match exactly what `synth` reported a moment ago (106 students, 1,698 training-attendance rows, and so on). That match is itself a small proof point worth noticing: nothing was dropped or duplicated between generation and ingestion.

**What to check:**

```sql
SELECT count(*) FROM feed.training_attendance;   -- matches synth's reported row count
SELECT count(*) FROM kobo.inbox;                 -- 0, always, on this path
```

## Stage 3 — the spine

No script. The spine's generated columns are defined in `db/migrations` and populate automatically the instant a row lands in `kobo.submission`.

**What to check:**

```sql
SELECT asset_uid, sub_id, submitted_at, consent, adm1, adm2, rsp_key
FROM kobo.submission ORDER BY sub_id DESC LIMIT 5;
```

The original `data` jsonb column sits alongside these, untouched — worth pointing out that nothing here ever edits the raw record, only reads from it.

## Stage 4 — canonical views

The views are already applied via `make migrate` (Stage 0a) — this stage needs nothing further from you by default. To demonstrate that they're regenerable from `forms/crosswalk.csv` rather than hand-maintained:

```bash
make views
# -> writes db/generated_views.sql from forms/crosswalk.csv
```

**What to check:**

```sql
SELECT * FROM ssv.v_rsp ORDER BY submitted_at DESC LIMIT 5;
SELECT * FROM ssv.v_adm ORDER BY submitted_at DESC LIMIT 5;
```

The columns are canonical names (`rsp_sex`, `rsp_age`), not Kobo paths — the same query works identically regardless of which synthetic project the row came from.

## Stage 5 — quality checks & remediation

```bash
make quality
```

**Expected output** — one line per rule, each a count of records it flagged:

```
decided_before_submitted         1
outside_project_dates            0
percentage_out_of_range          0
country_not_in_project            0
variety_reported_twice            1
mon_counts_inconsistent            0
respondent_sex_conflict            65
reconcile_mismatch                0
```

Two of these are deliberately planted, and finding exactly them (and nothing else in those two checks) is the pipeline working correctly: `decided_before_submitted: 1` and `variety_reported_twice: 1` are the two known problems named in `tests/acceptance/expected/registers_impurities.csv` (a proposal decided before it was submitted, and a variety release counted twice under two programs).

`respondent_sex_conflict` will typically be a nonzero double-digit number — this one isn't a named planted impurity, but a real, explainable finding: it flags any respondent whose sex was recorded differently across different submissions. The synthetic generator assigns each respondent's sex independently within each project's own loop, so a respondent who falls into the \~6% of people deliberately shared across two projects of the same program (the mechanism stage 6 uses to demonstrate program-vs-project reconciliation) can end up with two different sex values by chance. That's a believable side effect of the overlap mechanism, not a bug.

Everything else at zero is a clean pass — no dates outside project lifespans, no bad percentages, no country mismatches, sex-disaggregated counts all add up, and (since nothing here went through live Kobo) source and warehouse counts trivially agree.

**What to check:**

```sql
SELECT check_name, source_table, source_record_id, description, resolved_at
FROM kpi.finding ORDER BY created_at DESC LIMIT 20;
```

Flagged records are excluded from stage 6's calculations, never deleted — worth pointing out explicitly, since nothing in this pipeline silently discards data.

## Stage 6 — KPI queries

Run these three commands in order — each is its own stage, and each writes to different tables.

**`make engine` — computes KPI values**

```bash
make engine
```

Run with no `PERIOD=`, this computes every KPI for every period the warehouse has data for — that's the safest default and the one to use for a demo. If you instead run `make engine PERIOD=2025` (as the quick-reference table above shows), watch KPI 6 specifically: it comes back with 0 contributions, which looks like a failure but isn't. The synthetic data from `make synth` only ever generates submissions through 2024 — no project's window reaches 2025 — so a 2025-scoped run has nothing to compute KPI 6 from. `PERIOD=2024`, or no `PERIOD` at all, is what shows real numbers.

```sql
-- with PERIOD=2025: empty, by design
SELECT kpi_id, level, entity_id, period, basis, value, numerator, denominator
FROM kpi.kpi_value
WHERE kpi_id = 'KPI_6' AND period = '2025'
ORDER BY level, entity_id;

-- with PERIOD=2024, or no PERIOD: real rows
SELECT kpi_id, level, entity_id, period, basis, value, numerator, denominator
FROM kpi.kpi_value
WHERE kpi_id = 'KPI_6' AND period = '2024'
ORDER BY level, entity_id;
```

**`make contributions` — attributes each KPI value back to individual records**

```bash
make contributions
```

For the KPIs with a documented drill-down (KPI 6 from survey submissions, KPI 8 and KPI 18 from register rows), this walks every record that could count toward the KPI and marks it `included`, `duplicate`, or `flagged`. The two impurities planted in stage 5 (`VR-DUP1`, `PROP-BAD1`) show up here as `duplicate`/`flagged` — excluded from the total, rather than silently vanishing into it.

```sql
SELECT kpi_id, disposition, count(*)
FROM kpi.project_contribution
GROUP BY kpi_id, disposition
ORDER BY kpi_id, disposition;
```

**`make snapshot` — freezes the current numbers into history**

```bash
make snapshot
```

Run with no `PERIOD=`, this snapshots every period it finds a `live`-basis, project-level row for in `kpi.kpi_value` — not just the periods `make synth` generated. That's why a fresh run's snapshot spans roughly 2020 through 2027: it includes the 2020–2024 range from synthetic survey submissions, the wider 2023–2026 range `make synth` also writes for register data, and the access-fixture rows `make seed-access` inserts directly into `kpi.kpi_value` referencing grant periods out to 2027. All three are real periods with real rows behind them — the range is wide because the warehouse's own inputs are wide, not because anything is wrong.

```sql
SELECT period, count(*) FROM kpi.period_snapshot GROUP BY period ORDER BY period;
```

The demonstration worth making live: sum the project-level rows for one program and compare to that program's own row for the same KPI/period — they'll legitimately differ by however many synthetic respondents were seeded into two projects of that program (\~6%, by design). `kpi.project_contribution` names the exact record responsible for the gap.

## Stage 7 — dashboard & API, without the UI

This package has no `api/` or `dashboard/`, so there's no browser to click through. Everything the dashboard would show is already computed and sitting in the database, with no arithmetic left to do downstream — query it directly:

```sql
SELECT * FROM ssv.kpi_dashboard WHERE kpi_id = 'KPI_6' AND year = 2025 AND level = 'program';
SELECT * FROM kpi.program_result WHERE kpi_id = 'KPI_6' AND period = '2025';
```

**What to check:** the value, numerator, denominator, target and status columns are all pre-computed and sitting side by side — the same rows the dashboard's API would serve, just read one query away instead of through a screen.

## Verify — `make test`

```bash
make test
```

Expected output ends with a line like:

```
34 passed, 55 skipped in 2.87s
```

The skips are entirely the tests that need the dashboard/API (`api/`, `dashboard/`) this package doesn't include — 0 failures is the number to look for, not a specific passed/skipped split. Depending on how many times you ran `make engine` before this — once for a clean full run, or several times with different `PERIOD=` scopes while working through stage 6 above — you may see a slightly different count than someone else's run, e.g. 35 passed, 52 skipped instead of 34/55. That's not a bug: `make engine` opens a new row in `kpi.calc_run` every time it runs, and a test that checks something like "the latest calc\_run" can read differently depending on how much of that history is sitting in the database by the time you run the tests. Treat the exact passed/skipped numbers as informative, not as a fixed target — what matters is 0 failed.

```sql
SELECT id, period, status, started_at FROM kpi.calc_run ORDER BY started_at DESC LIMIT 10;
```

If you want a single clean baseline to compare against, `make demo-reset` alone reproduces it: in the Makefile it drops and recreates the database, then runs the whole chain — migrate, seed, seed-access, seed-publications, synth, ingest, quality, demo-targets, engine, snapshot, and test — automatically, once, ending with the same `make test` from this section. It's the one place in this package where a single command is the right tool, precisely because you're not trying to see each stage's output, just get back to a known-good state. You don't need to separately re-run the stages above afterwards — `make demo-reset` already did that for you.

## What's not in this package

| Left out | Why | Where to get it |
| --- | --- | --- |
| `api/` (Vapor/Swift read API), `dashboard/` (React SPA) | Stage 7 as a clickable UI — needs Swift 6.4+ and Node | The full `monitoring-and-evaluation` repo, or ask for the "full backend + dashboard/API" package variant |
| Live KoboToolbox integration | The packaged `make demo` uses the synthetic generator instead — no account, no network needed | The scripts (`sync.py`, `push.py`, `submit.py`) are present and functional here too; point them at a real account per `.env.example`, or see the SSV Pipeline Demo Runbook's Tier B section |
| Publications (Web of Science) and register-feed paths beyond what `seed-publications` loads | Out of scope for the survey-focused demo this package was built for | The full repo's `me_platform/ingest/wos/` |

## Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| `make: psql: command not found` | Install the PostgreSQL client tools — the Makefile shells out to `psql` directly for schema and seed loading, it doesn't use a Python driver for DDL |
| `ModuleNotFoundError: me_platform` | `pip install -e '.[dev]'` was skipped, or `$PY` isn't pointing at `.venv/bin/python` |
| A stage fails partway through | Run `make demo-reset` to start from a clean database — a partial prior run can leave state that trips a later stage |
| Figures don't match what's expected, or tests fail | `make demo-reset` first (the generator is seeded, so a fresh reset should always reproduce the same numbers); if it still fails after a reset, this package may be out of sync with the repo it was built from — ask for a fresh package |
| Want to see the dashboard, not just SQL | Not possible from this package — see "What's not in this package" above |

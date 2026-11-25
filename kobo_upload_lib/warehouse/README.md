# SSV Warehouse

Companion to the **Standardized Survey Vocabulary v1.2** and the **KPI–Vocabulary
Crosswalk**. Implements the pipeline: KoboToolbox template → REST API extraction →
raw JSON in PostgreSQL → generated columns + crosswalk-generated views → queryable
canonical variables → three-level KPI rollup in `ssv.kpi_dashboard`.

Validated end-to-end on PostgreSQL 16 against live hosted KoboToolbox
(28 August 2026), on real API payloads: flat slash-keys, repeat-group arrays,
select_multiple strings, reserved codes. The findings from that run are in the
PoC report in the project's `docs/` folder.

**Current version: SSV v1.2** (24 November 2026, tag `ssv-v1.2.0`): 27 modules,
297 variables, 40 scales, and three kinds of record — interviews, field
measurements (`adm_mode = field_measurement`) and event reports
(`adm_mode = event_report`). The v1.2 crosswalk is `../vocabulary/v1.2/crosswalk.csv` and its
generated views are `../vocabulary/v1.2/views.sql`; `crosswalk.csv` and `views.sql` are the
original v1.2 seed, kept because the tests below still use them. How versions are
built, loaded into KoboToolbox and superseded: `LIBRARY_VERSIONING.md`. What
changed: `vocabulary/v1.2/library-blocks/CHANGELOG.md`.

## Files

`CATALOG.md` describes every file in this repository, grouped by role, with a
reference order for each common task. The four to know first:

| File | Purpose |
|---|---|
| `schema.sql` | Schemas `kobo` (raw landing) and `ssv` (vocabulary layer): helper functions, asset registry, submission table with core generated columns, sync bookmark, generic long view |
| `../vocabulary/v1.2/crosswalk.csv` | The crosswalk for SSV v1.2 (built by `library/build_crosswalk_v1_2.py`). `crosswalk.csv` is the original v1.2 seed — one row per canonical variable: module, Kobo path, type, scale, repeat group. Extend this as the single source of truth |
| `generate_views.py` | Reads `crosswalk.csv`, emits `CREATE VIEW` SQL (each view dropped and rebuilt): one view per module (`ssv.v_adm`, `ssv.v_use`, … `ssv.v_evt`), returning only the submissions that use the module, and one per repeat group (`ssv.v_net_net_alters`, `ssv.v_evt_evt_participants`) |
| `kobo_sync.py` | Incremental extraction from the Kobo v2 API (`/api/v2/assets/{uid}/data.json`), id-based paging, upsert on `(asset_uid, sub_id)`; `--reconcile` proves completeness (source vs warehouse counts, logged to `kobo.reconcile_log`, non-zero exit on mismatch) |

## Setup

```bash
# 1. Apply the schema
psql "$PG_DSN" -f schema.sql

# 2. Generate and apply the vocabulary views (SSV v1.2.0)
python3 generate_views.py ../vocabulary/v1.2/crosswalk.csv > ../vocabulary/v1.2/views.sql
psql "$PG_DSN" -f ../vocabulary/v1.2/views.sql

# 2a. Program hierarchy and KPI views (see "KPI Dashboard extension" below)
psql "$PG_DSN" -f org_schema.sql

# 2b. Load the crosswalk as a table, for checks.sql
psql "$PG_DSN" -c "TRUNCATE ssv.crosswalk" \
  -c "\copy ssv.crosswalk FROM '../vocabulary/v1.2/crosswalk.csv' WITH (FORMAT csv, HEADER true)"

# 3. Register each form (asset) once
psql "$PG_DSN" -c "INSERT INTO kobo.asset (asset_uid, survey_code, title, vocab_version)
                   VALUES ('aXXXXXXXXXXXXXXXXXXXXXX', 'EF2', 'Endline Farmer Survey II', '1.2.0');"
# (org_schema.sql adds kobo.asset.project_id: set it, or the form counts in no KPI)

# 4. Sync (then schedule from cron)
export KOBO_URL=https://kf.kobotoolbox.org   # or your server
export KOBO_TOKEN=...                        # Account settings → Security → API key
export PG_DSN=postgresql://user:pass@host:5432/warehouse
pip install requests "psycopg[binary]"
python3 kobo_sync.py            # incremental
python3 kobo_sync.py --full     # re-pull (captures edited submissions)
python3 kobo_sync.py --reconcile        # source vs warehouse counts per asset; exit 2 on mismatch
python3 kobo_sync.py --reconcile --fix  # ...and --full any mismatched asset, then re-check
```

> **Note:** on a freshly deployed form, `kobo_sync.py` will correctly report
> `upserted 0 submission(s)` — nothing has been submitted yet. Enter a record
> through the form's Enketo "Collect data" link or run `submit_test_data.py`
> (see the testing sections below), then sync again.

### Running on a schedule: how you know nothing is duplicated or missed

Duplicates are impossible by construction: `kobo.submission` is keyed on
`(asset_uid, sub_id)` and the sync upserts, so re-running, overlapping runs,
or a crash-and-retry can at worst rewrite an identical row. Omissions have
three causes with three answers: *missed new submissions* (the id-paged sync
advances its bookmark only after the rows are committed), *edits* (Kobo keeps
the `_id` on edit, so only `--full` revisits them), and *deletions at the
source* (kept in the warehouse by design). `--reconcile` is the proof: it asks
Kobo for each asset's submission count without transferring data and compares
it with the warehouse, logging every check to `kobo.reconcile_log`
(`kobo.reconcile_status` shows the latest per asset — what a dashboard's
"reconciled ✓" reads). A suggested schedule:

| When | Command | Why |
|---|---|---|
| Weekly | `kobo_sync.py && kobo_sync.py --reconcile` | pull new data, then prove it is complete; a non-zero exit is the alert |
| Monthly, or after an editing campaign | `kobo_sync.py --full` | pick up edited submissions; always safe to run |
| On any reconcile failure | `kobo_sync.py --reconcile --fix` | re-pull only the mismatched asset(s) and re-check |

`warehouse > source` on an asset means submissions were deleted in Kobo; the
warehouse keeps them (immutable raw layer). Decide explicitly whether that is
what you want before treating it as a failure.

### Submitting programmatically on hosted KoboToolbox (kobotoolbox.org)

Verified against the live global server (Aug 2026); three behaviors matter:

1. **The legacy v1/KoBoCAT endpoints are retired** — `kc.kobotoolbox.org`
   returns HTTP 410 Gone. The OpenRosa `/submission` endpoint now lives on the
   main domain (`https://kf.kobotoolbox.org/submission`), which is
   `submit_test_data.py`'s default.
2. **Submissions must identify the form by its asset UID**, not the XLSForm
   `form_id`: KPI-deployed forms are registered under the UID (`aXXXX…`, from
   the form URL). Set `KOBO_ASSET_T` / `KOBO_ASSET_A` / `_B` / `_C` and the
   submitter uses them as the XML root id (the same shape Enketo sends).
   An HTTP 404 "Not found" on submission almost always means this identifier
   is wrong. Legacy self-hosted KoBoCAT servers match the `form_id` instead —
   leave the variables unset there.
3. **Token auth works** on the OpenRosa endpoint (`Authorization: Token …`).

```bash
export KOBO_ASSET_T=aXXXXXXXXXXXXXXXXXXXXXX   # the deployed form's asset UID
python3 submit_test_data.py --form t -n 10
python3 kobo_sync.py
```

## Design rules

**Raw layer is immutable.** `kobo.submission.data` holds the API JSON untouched —
the audit trail the KPI Framework's drill-down requires. All interpretation
(reserved codes → NULL, type casts, select_multiple → arrays) happens in helper
functions and views.

**Generated columns for the spine only.** Submission metadata plus the
template-core fields (consent, admin units, respondent key, sex, study arm) are
STORED generated columns — indexed, filterable, and fixed. Everything else lives
in views so vocabulary growth never rewrites the table: edit the crosswalk (`../vocabulary/v1.2/crosswalk.csv`),
re-run `generate_views.py`, re-apply. The core columns assume the template
convention *module = Kobo group* (paths like `rsp/rsp_sex`); legacy forms with
different paths are served entirely by crosswalk views (give each legacy form its
own crosswalk file with its actual paths).

**Interview date, not upload date.** `submitted_at` is when the record reached
the server, which can be weeks after the interview. `interviewed_at` takes the
form's `start` metadata, else `today`, else the upload time, and the KPI views
assign each record to the year of `interviewed_at`. The library-built forms all
carry `start`, `end` and `today`; add them to any other form (the Kobo form
builder includes `start` and `end` by default).

**Core fields: every form carries them.** A form's records reach the KPI views
only through four fields: consent (`adm/adm_consent`), region
(`adm/adm_adm1`), sex (`rsp/rsp_sex`) and a respondent ID
(`rsp/rsp_program_id` or `rsp/rsp_roster_id`, which become `rsp_key`). Without
the ID a record silently drops out of the respondent counts; without sex or
region it drops out of the breakdowns. Three layers keep them in place:

1. *Built in.* `assemble_form()` in `library/ssvlib.py` keeps the core fields
   even when a form's build script drops them, makes them required, and stops
   the build if one is still missing (`CORE` there lists them).
2. *Checked before upload.* `deploy_projects.py` refuses a form without them;
   `deploy_projects.py --check my_form.xlsx` checks any XLSForm, including one
   made by hand or in the Kobo form builder.
3. *Flagged in the warehouse.* `ssv.core_gaps` (section 8 of `checks.sql`)
   counts, per form, the records missing a core field. Expect zero rows.

A form that goes without a field on purpose (an anonymous survey, a
consent-waived monitoring checklist) names it in a calculate called
`ssv_exempt` (`calculation` `'adm_consent'`, space-separated for several); the
build scripts pass `exempt={key: reason}`. The value travels with every
submission, so `ssv.core_gaps` lists it as exempt rather than as a gap. A
roster's "other" option is not an ID: ask for `rsp_program_id` whenever the
roster does not identify the person (see the NSC, PSF and SCF forms).

**Reserved codes.** `-97` not applicable, `-98` refused, `-99` don't know.
`ssv.num()` returns NULL for these; set `keep_code=y` in the crosswalk to add a
`<var>_code` companion column carrying the code.

**Repeat groups.** The Kobo API returns repeats as JSON arrays whose element keys
keep the full path (`net/net_alters/alter_name`). The generator emits one child
view per repeat with `repeat_index` (1-based), joined to the parent by
`(asset_uid, sub_id)`. Legacy *flattened* repeats (`tie1_name` … `tie5_name`)
should be mapped in the crosswalk as five plain variables, then reshaped into the
same child structure with a small UNION view if cross-study alter-level analysis
is needed.

**Timestamps.** `text::timestamptz` is not IMMUTABLE (session-timezone
dependent), so generated columns use `ssv.ts_utc()`, which anchors zoneless
Kobo timestamps to UTC explicitly.

**Form versions.** `__version__` is stored per submission. If a redeployment
renames groups/fields, record the mapping in `kobo.asset_version.path_changes`
and reflect it in the crosswalk (coalesce old and new paths in a view if both
generations of submissions coexist).

## Query examples

```sql
-- Usage frequency by sex, one study
SELECT rsp_sex, use_freq, count(*)
FROM ssv.v_use u JOIN kobo.submission s USING (asset_uid, sub_id)
WHERE u.survey_code = 'EF2'
GROUP BY 1, 2 ORDER BY 1, 2;

-- Alters (network roster), exploded one row per alter
SELECT sub_id, repeat_index, alter_name, alter_role, alter_trust
FROM ssv.v_net_net_alters;

-- Everything a respondent answered, long format
SELECT kobo_path, raw_value FROM ssv.answers_long WHERE rsp_key = 'FP-0042';

-- KPI 6 style: distinct trained partners, sex-disaggregated (Framework §6.2)
SELECT rsp_sex, count(DISTINCT rsp_key)
FROM kobo.submission WHERE consent GROUP BY rsp_sex;
```

## Extending

1. Add rows to `../vocabulary/v1.2/crosswalk.csv` (new variables, new modules, new repeat groups).
   A new vocabulary version gets its own file; see `LIBRARY_VERSIONING.md`.
2. `python3 generate_views.py ../vocabulary/v1.2/crosswalk.csv > ../vocabulary/v1.2/views.sql && psql -f ../vocabulary/v1.2/views.sql`.
3. Reload `ssv.crosswalk` from the same file so `checks.sql` agrees with the views.
4. Nothing else — the raw table and sync are unaffected.

Valid `pg_type` values: `text`, `numeric`, `yesno`, `select_multiple`, `date`,
`timestamptz`.

## Testing: two levels

The kit ships two test setups that verify different claims. Run them in order.

**Level 1 — the pipeline test: `ssv_template_test.xlsx`.** One form that
deliberately packs every mechanical feature into a single instrument: ten
modules, a cascading location select, consent gating, reserved-code
constraints, select_multiples, eight scales from the library, and the
`net_alters` repeat group. Deploy it, submit a handful of records (manually or
with the submitter), sync, and you have verified every moving part of the kit
against real Kobo — API paths, generated columns, code→NULL handling, array
explosion, the sync bookmark. One asset, one registration row, minimal setup.
If anything in the chain is broken, this form finds it with the least effort
and only one place to look.

**Level 2 — the standardization test: the three TPL forms (next section).**
Each TPL form is individually simpler than the level-1 form — real studies
don't carry every module. What they test only emerges *between* them: three
differently-shaped questionnaires built from the same template landing in one
warehouse and staying coherent. Specifically: the shared spine populating
across assets; the same variable (`per_useful_ext`) queried across two forms
in one statement with no per-form logic; two repeat groups of different shapes
(`net_alters` vs `frm_livestock`) coexisting as separate child views; a
consent-waived monitoring form degrading gracefully next to research forms;
the total + _m + _f convention surviving end to end; and — what level 1 cannot
test at all — governance: TPL-A's deliberately unmapped new question and
TPL-B's planted naming defect exist so you can watch `checks.sql` catch both,
then practice the remediation (a crosswalk row, not a redeployment). The KPI
drill-down through `ssv.kpi_map` is also only meaningful here, since it spans
forms.

Recommended sequence: get one clean sync out of level 1 first (a short,
low-risk exercise that de-risks everything mechanical), then run the level-2
exercise, which is really a rehearsal of how the system is operated —
onboarding multiple studies, catching drift, extending the vocabulary.

## The three-form standardization test suite

Added alongside the single test form — three XLSForms that extend the template
the way real instruments did, plus the machinery to verify the multi-form
promises:

| File | Role |
|---|---|
| `ssv_tpl_a_adoption.xlsx` | TPL-A tool-adoption follow-up. Adds `per_ease` and `cmp_prefer_by_purpose` (mapped in the crosswalk) and `use_voice_notes` — a NEW concept **deliberately left unmapped** (not in v1.2; a candidate for a later version) |
| `ssv_tpl_b_baseline.xlsx` | TPL-B baseline household. HHD/FRM/FSN/ECO modules, a `frm_livestock` repeat group, and a **planted defect**: `use_frequency` instead of the canonical `use_freq`, deliberately unmapped |
| `ssv_tpl_c_monitoring.xlsx` | TPL-C agent monitoring. Consent-waived administrative mode (`adm_mode` calculated to `monitoring`, no consent question), MON module with sex-disaggregated counts constrained to total = m + f |
| `build_test_forms_abc.py` | Regenerates all three forms |
| `checks.sql` | The verification suite: unmapped-path report, coverage matrix, cross-form payoff query, m+f integrity, consent-by-mode, repeat-group child views, KPI drill-down via `ssv.kpi_map`, core-field gaps per form (`ssv.core_gaps`) |

`schema.sql` now also creates `ssv.crosswalk` (the crosswalk as a table, loaded
with `\copy` — see checks.sql header) and `ssv.kpi_map`, the KPI–Vocabulary
Crosswalk as data: one row per (KPI, variable, relationship), seeded for the
survey-relevant KPIs. KPIs are not labels on questions — the mapping is
many-to-many and lives here, not in the forms.

`submit_test_data.py` now targets all three forms (`--form a|b|c|all`).

### Running the exercise

```bash
# deploy the three XLSForms in Kobo, then register them:
#   INSERT INTO kobo.asset VALUES ('<uid_a>', 'TPL-A', 'Adoption follow-up', '1.2'),
#                                 ('<uid_b>', 'TPL-B', 'Baseline household', '1.2'),
#                                 ('<uid_c>', 'TPL-C', 'Agent monitoring',   '1.2');
python3 submit_test_data.py -n 30              # submit test records (all forms)
python3 kobo_sync.py                           # pull into Postgres
psql "$PG_DSN" -c "TRUNCATE ssv.crosswalk"
psql "$PG_DSN" -c "\copy ssv.crosswalk FROM 'crosswalk.csv' WITH (FORMAT csv, HEADER true)"
psql "$PG_DSN" -f checks.sql
```

Expected: check #1 lists exactly `use/use_voice_notes` (TPL-A) and
`use/use_frequency` (TPL-B) and nothing else; check #3 returns one row per form
with no UNIONs; check #4 returns zero rows; check #5 shows true/false for A and
B, NULL for the consent-waived C. Remediate the defect the production way —
add a crosswalk row mapping `use_freq` to the legacy path `use/use_frequency`
for that asset, regenerate views — rather than redeploying the form.

The whole suite was verified end-to-end against PostgreSQL 16 with simulated
Kobo API payloads (80 submissions across the three forms).

## KPI Dashboard extension (org_schema.sql)

Extends the warehouse with the Institution > Program > Project hierarchy and
a three-level KPI computation layer. Apply after `schema.sql`:

```bash
psql "$PG_DSN" -f org_schema.sql
python3 generate_dashboard_dataset.py    # synthetic demo dataset (see below)
psql "$PG_DSN" -f dashboard_queries.sql  # demonstration queries
```

**Model:** `org.program` and `org.project` carry the hierarchy;
`kobo.asset.project_id` links every form — and therefore every submission —
into it (NULL = not project-scoped, excluded from KPI views). `org.kpi` is
the 20-KPI registry with per-KPI aggregation rules (count_distinct, sum,
percentage, ratio, latest_status, average); `org.kpi_target` enables
target-vs-actual status; `org.admin_metrics` holds administrative KPI
records (mock in the demo — real registries later).

**Computation rules (Framework §6.2, enforced by construction):**
`ssv.kpi_survey_values` aggregates from respondent-level rows with GROUPING
SETS at project/program/institution grain — COUNT(DISTINCT rsp_key) at
higher grains deduplicates people active in several projects, and
percentages are recomputed from numerator/denominator at every level, never
averaged. `ssv.kpi_admin_values` rolls up admin records by each KPI's rule.
`ssv.kpi_dashboard` unions both into the single query surface (category,
KPI, level, entity, year, value, target, status).

**Demo dataset:** `generate_dashboard_dataset.py` writes ~16k API-shaped
submissions directly into `kobo.submission` (as if synced; live Kobo is
deliberately bypassed — plan limits, and the live path is proven by the
PoC): 4 programs x 4-5 projects, staggered 2020-2024, 150-400 respondents
per project-year, partial panel with ~6% cross-project overlap, injected
trends (growth in most projects, program RES lagging, project CSC-03
declining), plus mock admin metrics and institution targets. Fixed RNG
seed; `--wipe` removes everything (SYN-prefixed).

KPI 6/6a/12 use stated demo proxies (see `org.kpi.definition`) until MELIA
validates the real definitions.

## Pre-publication checklist (from "Plausible but Wrong")

The full pitfalls catalogue — plausible-but-wrong query, correct query, and
rule, for every trap, with verified examples — is in the docs set
(`Data_Presentation_Pitfalls.docx`). The two-minute version, for any figure
before it ships:

1. Number taken from `ssv.kpi_dashboard` at the level being reported — never
   derived by summing/averaging lower-level numbers (people span projects;
   percentages weight unevenly).
2. Cumulative figures are DISTINCT over the window, not sums of annual values.
3. `org.kpi.agg_rule` checked; `latest_status` KPIs shown as current state.
4. Percentage denominators = the people actually asked (never-asked forms and
   skip-logic exclusions handled; refusal treatment stated).
5. Zeros are true values ("among sellers" stated where excluded).
6. Refusals excluded with `consent IS DISTINCT FROM false` — never
   `WHERE consent` (which also drops consent-waived monitoring forms).
7. Repeat-group child views aggregated at their own grain BEFORE joining
   (fan-out distorts parent-level averages).
8. select_multiple base labeled: % of respondents vs % of mentions.
9. Unit stated: persons (`DISTINCT rsp_key`) vs interviews (the panel means
   one person ≈ up to five interviews).
10. Same scale ID across compared studies; cell n shown and above threshold;
    no synthetic demo numbers in program communications; PROVISIONAL
    definitions quoted where `org.kpi.definition` says so.

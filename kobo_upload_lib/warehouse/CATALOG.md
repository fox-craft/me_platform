# SSV Warehouse Catalog

What every file in this repository is, and which order to reference them in
depending on what you're doing. Companion documents (Word) live in the
project's `docs/` folder and are listed at the end.

## Files by role

### Documentation (read these, in this order)

| File | What it is |
|---|---|
| `README.md` | The front door: setup steps, design rules, hosted-KoboToolbox findings, testing guide, KPI-dashboard extension, pre-publication checklist. Start here. |
| `CATALOG.md` | This file — the map of everything else. |
| `LIBRARY_VERSIONING.md` | How a vocabulary version is built, released, loaded into KoboToolbox and superseded, and the version rule (minor versions only add). |
| `RUNBOOK.md` | A guided 60–90 minute hands-on walkthrough of the whole database, from raw JSON to traffic-lit KPIs, including the deduplication story. The team-onboarding document. |

### Core pipeline (the production path)

| File | What it is |
|---|---|
| `schema.sql` | The warehouse foundation: `kobo` (raw landing) and `ssv` (vocabulary) schemas — helper functions, asset registry, submission table with generated spine columns, sync bookmark, reconciliation log, crosswalk and KPI-map tables. Apply first; idempotent. |
| `../vocabulary/v1.2/crosswalk.csv` | **The crosswalk for the current version, SSV v1.2** (built by `library/build_crosswalk_v1_2.py`; `vocabulary/pilot/crosswalk_v1.3.csv` kept). Same columns as below. |
| `crosswalk.csv` | The original v1.2 seed, still used by the test forms. **The single source of truth for structure**: one row per canonical variable (module, Kobo path, type, scale, repeat group). Editing this file — not SQL — is how the vocabulary grows and how legacy paths are remediated. |
| `requirements.txt` | Python dependencies for every script here (`pip install -r requirements.txt`). |
| `generate_views.py` | Turns a crosswalk file into the typed view layer: one view per module (only the submissions that use the module), one per repeat group, COALESCE merging for multi-path variables. Re-run after every crosswalk change. |
| `../vocabulary/v1.2/views.sql` | The generator's output for `../vocabulary/v1.2/crosswalk.csv`: 23 module views and 12 repeat views. Regenerate rather than edit. |
| `views.sql` | The generator's output for `crosswalk.csv` (the v1.2 seed). |
| `kobo_sync.py` | Incremental extraction from the KoboToolbox REST API into `kobo.submission` — id-paged, upserting, `--full` to capture edits, `--reconcile` to prove completeness (source vs warehouse counts, logged; `--fix` re-pulls mismatches). The script that runs on a schedule in production. |

### KPI dashboard layer

| File | What it is |
|---|---|
| `org_schema.sql` | The Institution → Program → Project hierarchy, the 20-KPI registry (aggregation rules, sources, `sort_order` for presentation), targets, admin metrics, and the three-level KPI computation views culminating in `ssv.kpi_dashboard` — the one query surface a front-end needs. Apply after `schema.sql`. |
| `generate_dashboard_dataset.py` | Synthetic demo dataset: 4 programs × 18 projects, 2020–2024, ~16k submissions with planted trends and a partial panel, plus mock admin metrics and targets. Fixed seed; `--wipe` resets. Writes directly into Postgres (deliberately bypasses live Kobo). |
| `dashboard_queries.sql` | Nine core demonstrations: executive view, drill-down, trends, program comparison, underperformer detection, the no-double-counting proof, percentage recomputation, audit path, source mix. |
| `exploration_queries.sql` | Seven analytical patterns beyond the core set: sex disaggregation, arms, panel behavior, the double-counted individuals, perception-vs-adoption, cumulative reach, target trends. |
| `checks.sql` | The data-quality suite for the multi-form test: unmapped-path report (drift detection), coverage matrix, cross-form payoff, m+f integrity, consent-by-mode, repeat views, KPI drill-down. |

### API specification (`api/`)

| File | What it is |
|---|---|
| `api/openapi.yaml` | OpenAPI 3.1 contract for the read-only KPI Dashboard API: 23 endpoints over `ssv.kpi_dashboard` and the registry/hierarchy/status tables, with the presentation rules (numerator/denominator, dedup, suppression, sortOrder) built into the schemas. Lint with `npx @redocly/cli lint api/openapi.yaml`. |
| `api/openapi.html` | Browsable reference rendered from the spec (`npx @redocly/cli build-docs`). Regenerate, don't edit. |

### Question Library blocks (`library/`)

The current blocks are SSV v1.2: `vocabulary/v1.2/library-blocks/` (27 blocks, with `README.md`
and `CHANGELOG.md`), built by `library/build_blocks_v1_2.py` from
`vocabulary/v1.2/vocabulary.json`, loaded with `library/load_library_version.py`
(see `LIBRARY_VERSIONING.md`). The v1.2 example forms are built by
`library/examples/build_cas_form_v12.py` (cassava trial, field measurement) and
`library/examples/build_sev_form_v12.py` (scaling-event report). The rows below
describe the v1.2 tooling the later versions grew from; `library-blocks/` and
`library-collections/` are v1.2 (23 modules).

| File | What it is |
|---|---|
| `library/ssv_adm_block.xlsx` | KoboToolbox Question Library block for Module ADM (Administration): enumerator, mode with CATI readiness, anonymous-mode flag, consent script + agreement + comprehension check + decline reason, eligibility, ID scan, four-level gazetteer cascade, site type, GPS, study arm. No settings sheet, so Kobo imports it as a block. Every name is canonical, so forms built from it feed the spine unchanged. |
| `library/ssvlib.py` | Shared helpers for all block builders: `r()`/`c()` row makers, the scale library as choice lists (`S[...]`), `numeric_constraint()` admitting reserved codes, `write_block()` (no settings sheet unless `settings=` is passed; duplicate-name guard), and `assemble_form()` — the form-builder-in-code used by the example questionnaires (drop, replace lists, extend, relabel, gate, prune). |
| `library/build_library_adm.py` | The ADM block as data on top of `ssvlib`; regenerate after edits and validate with pyxform. |
| `library/build_library_TEMPLATE.py` | Copy to `build_library_<module>.py` to start the next module block (RSP, USE, …). |
| `library/build_all_blocks.py` | Generates all 23 module blocks into `library-blocks/` from `vocabulary/v1.2/vocabulary.json` + `crosswalk.csv` + overrides, and writes that folder's manifest README. |
| `vocabulary/v1.2/vocabulary.json` | The vocabulary document's module variable tables and scale library, extracted as data for the generator. `vocabulary_v1.1.json` is kept for reference. |
| `library/extract_vocab.py` | Re-extracts `vocabulary_vX.Y.json` from the vocabulary .docx (python-docx). Run it after every change to the document, then `build_all_blocks.py`. |
| `library-blocks/NN_ssv_<module>_block.xlsx` | One validated Question Library block per module, numbered in vocabulary order (01 ADM … 23 MON); `library-blocks/README.md` is the manifest of ready questions vs `[DESIGN REQUIRED]` placeholders. |
| `library/build_module_collections.py` | Splits each module block into separate library items (questions, or small blocks where questions reference each other), validates each with pyxform, and writes `library-collections/NN_ssv_<module>.json` plus that folder's README. |
| `library/load_module_collections.py` | Loads `library-collections/` into a KoboToolbox Library through the API (`KOBO_URL`, `KOBO_TOKEN`): one collection per module, items tagged `ssv-<module>`. Skips existing collections unless `--replace`. |
| `library-collections/NN_ssv_<module>.json` | The 23 per-module collections (271 items) as data for the loader; `library-collections/README.md` counts items per module. |
| `library/README.md` | How to load a block, what a project must customize (roster, gazetteer, consent script), how to gate the host form on consent, and the block-to-warehouse column map. |
| `library/examples/build_tracer_ii_form.py` | Worked example for the tutorial: assembles the Tracer II questionnaire (GIZ E4D / IITA–OLAM, Uganda) from eleven blocks — drops, real choice lists, study extensions, relabels, consent gate, settings — and writes `tracer_ii_from_blocks.xlsx` (95 questions, validated). |
| `library/examples/tracer_ii_end_to_end.sql` | Runs the tutorial's warehouse section end to end on a database with the schema applied: registers program E4D / project OLAM-LI and asset TR2, loads the example interview and the crosswalk, prints the spine, views, drift report and the KPI dashboard rows. `psql "$PG_DSN" -f library/examples/tracer_ii_end_to_end.sql` from the repo root. |
| `library/examples/build_ef2_form.py`, `build_cb_form.py` | The ICT4BXW Endline Farmer Survey and Chatbot User Survey (Rwanda, phone) assembled from blocks with `ssvlib.assemble_form` — block questions only, so both forms are drift-free; outputs `ef2_from_blocks.xlsx`, `cb_from_blocks.xlsx`. |
| `library/deploy_projects.py` | Creates and deploys KoboToolbox projects from the block-built forms of the source questionnaires (`KOBO_URL`, `KOBO_TOKEN`); its table lists all 21 sources with their vocabulary codes and which have a form. `--first N`, source codes, `--draft`, `--replace`, `--list`. |
| `library/examples/build_ug_form.py` | The SWOT-AHP expert-elicitation workshop (UG, Uganda) from blocks: PRO profile plus the reference design for the ELI module (element repeats, filtered sub-item validation, additions, SWOT repeats, model completion); outputs `ug_from_blocks.xlsx` (24 questions). |
| `library/examples/build_ef1_form.py` | The ICT4BXW Endline Farmer Survey 2023 (EF1, Rwanda) from blocks: one form routed to farmers and farmer promoters, the promoter's per-tool questions as the `use_by_tool` repeat; outputs `ef1_from_blocks.xlsx` (114 questions). |
| `library/examples/crosswalk_additions_ug_ef1.csv` | The 77 UG and EF1 question paths `crosswalk.csv` does not yet map (PRO, ELI repeats, EF1 extensions and per-tool repeat); append before pulling those projects. |
| `library/examples/generate_worked_dataset.py` → `worked_dataset/` | 135 hand-shaped interviews across the three block-built forms, one hierarchy (E4D/OLAM-LI, BXW/BXW-APP, BXW/BXW-CHAT), targets and admin records, engineered so dedup across projects, per-level percentages, consent exclusion and all three statuses are visible; `worked_dataset_load.sql` loads it, `worked_dataset_queries.sql` is the guided reading, `README.md` explains the numbers. |
| `library/examples/tracer_ii_example_submission.json` | One filled-in Tracer II interview as KoboToolbox submits it (real crops, animals, foods, trainings, UGX amounts); load it to reproduce the tutorial's spine, view and drift-report output. |

### Test forms and test data

| File | What it is |
|---|---|
| `ssv_template_test.xlsx` | Level-1 test form: every template feature in one instrument (all modules, cascade, consent gate, reserved codes, repeat group). Deploy to Kobo for the pipeline test. |
| `ssv_tpl_a_adoption.xlsx` | Level-2 form A: adoption follow-up; carries `use_voice_notes`, a new concept deliberately unmapped (not in v1.2; a candidate for a later version). |
| `ssv_tpl_b_baseline.xlsx` | Level-2 form B: baseline household with a livestock repeat group and the **deliberately planted defect** `use_frequency` (wrong name for `use_freq`) — do not "fix" the form; the defect exists to be caught by `checks.sql` and remediated via the crosswalk. |
| `ssv_tpl_c_monitoring.xlsx` | Level-2 form C: consent-waived agent monitoring with sex-disaggregated counts (total = m + f). |
| `build_test_form.py` / `build_test_forms_abc.py` | Regenerate the XLSForms above (openpyxl; validate with pyxform after edits). |
| `submit_test_data.py` | Generates randomized test submissions and POSTs them through the OpenRosa channel (the same one Enketo uses). `--form t|a|b|c|all`; requires the deployed asset UIDs (`KOBO_ASSET_*`) on hosted KoboToolbox. |

## Reference order by task

**"I'm new to this project"** →
`README.md` (top half) → `RUNBOOK.md` at a psql prompt → this catalog for
everything else. For the why behind it all, the `docs/` overview document.

**"I'm standing up the pipeline"** →
`README.md` Setup → `schema.sql` → `generate_views.py` + `../vocabulary/v1.2/views.sql` → `org_schema.sql` → `\copy` the crosswalk →
register assets → `kobo_sync.py` → the README's hosted-KoboToolbox notes
when submissions or sync misbehave.

**"I'm testing against live Kobo"** →
README "Testing: two levels" → deploy `ssv_template_test.xlsx` →
`submit_test_data.py --form t` → sync → then the three TPL forms →
`checks.sql` → remediate the planted defect via `crosswalk.csv`.

**"I'm building the KPI dashboard / demo"** →
`org_schema.sql` → `generate_dashboard_dataset.py` → `dashboard_queries.sql`
→ `exploration_queries.sql`. Front-ends read `ssv.kpi_dashboard`
(`ORDER BY sort_order`), nothing else — through the API in `api/openapi.yaml`.

**"I'm an analyst preparing figures"** →
`RUNBOOK.md` Parts 5–6 → the pre-publication checklist at the end of
`README.md` → the full pitfalls catalogue in `docs/`.

**"I'm extending the vocabulary"** →
`LIBRARY_VERSIONING.md` → *Maintaining the SSV* and Exercises F–G (documentation
package, track 3) → edit the version's crosswalk → `generate_views.py` → apply →
reload `ssv.crosswalk` → re-run `checks.sql` #1 (the unmapped-path report) to confirm.

## Companion documents (the `docs/SSV-v1.4-Documentation` package, still labelled v1.4)

The documentation is arranged in an overview and three tracks; sources are in the
project's `docs/` folder.

- **0-Overview** — *The Standardized Survey Vocabulary (SSV): Overview and How to Use It* and the *Library Blocks Overview*: what the SSV is, the 27 blocks, the five rules, which track is yours.
- **1-Form-designers** — *Designing Forms with the SSV Library* (guide Parts 1–6), Exercises A–E with answer keys, the example questionnaires (cassava trial CAS, scaling-event report SEV), offline web pages.
- **2-Reference** — the block reference (every question of every block), *Scales and Codes* (S1–S40 and the reserved codes), `Vocabulary_Variables_With_Examples.xlsx`, the v1.2 change log and `LIBRARY_VERSIONING.md`.
- **3-Data-team** — *Maintaining the SSV* with Exercises F–G and their datasets; `Pipeline_Explainer_1`–`7` (forms and deployment, extraction and reconciliation, the spine, canonical views, quality checks, KPI queries, testing data); `Warehouse_Schema_Reference.docx`; `Pipeline_Design_Notes.docx`; this repository's `README.md`, `RUNBOOK.md` and `CATALOG.md`.

Superseded and kept for the record in `docs/_superseded/`: `Survey_Standardization_System_Overview.docx`,
`Survey_Standardization_PoC_Report.docx`, `Standardized_Survey_Vocabulary_v1.1.docx` / `v1.2.docx`
and `Tutorial_Building_a_Survey_from_Library_Blocks.docx`. KPI-dashboard documents (`KPI_Vocabulary_Crosswalk.docx`,
`KPI_Dashboard_*`, `Data_Presentation_Pitfalls*`, `Research_Outputs_KPI_Design_Note.docx`, `API_Specification_Guide.docx`)
stay in `docs/` and are not part of the SSV documentation package.

Also outside the package:

- `../research-outputs-poc/` (sibling folder, not in this repo) — working PoC of `Research_Outputs_KPI_Design_Note.docx` on synthetic data: `pub_schema.sql` (shares `org.*` and replaces `ssv.kpi_dashboard` so KPI 1–3 are computed), a generator of Web of Science-shaped records for 20 scientists × 5 years with planted name defects and an answer key, the tiered matcher with review queue and alias learning, and a guided reading; `run_poc.sh` runs it end to end on a database with this repo's schema applied

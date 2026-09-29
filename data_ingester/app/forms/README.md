# forms — Kobo form templates and component library (deliverable 3; internal)

From `vendor/ssv-warehouse`: `library/` (vocabulary v1.1, `ssvlib.py`, block
builders), `library-blocks/` (23 XLSForm blocks), `ssv_tpl_*.xlsx` templates,
`build_test_form*.py`, `crosswalk.csv` (the canonical variable ↔ Kobo path
map) and `generate_views.py`, which turns the crosswalk into the module views
in `db/migrations/0007_views_survey.sql` (Part 1). Regenerate with `make views`
after a crosswalk change.

Not presented at the client demo; maintained by DRMU/MELIA staff.

-- =============================================================================
-- Tracer II end-to-end walkthrough (tutorial sections 11–13, plus the KPI layer)
--
-- Run from the repository root (paths are relative), against a database that
-- has schema.sql, views.sql and org_schema.sql applied:
--
--   psql "$PG_DSN" -f library/examples/tracer_ii_end_to_end.sql
--
-- What it does, in order:
--   1. registers the hierarchy the Tracer sits in (program E4D, project OLAM-LI)
--   2. registers the form as asset TR2 linked to that project
--   3. loads the one filled-in interview from tracer_ii_example_submission.json
--      (exactly what kobo_sync.py would upsert from the API)
--   4. loads the crosswalk so the drift check can run
--   5. shows the spine, the canonical views, the drift report, and the KPI
--      dashboard rows the interview produces
-- Idempotent: re-running upserts the same rows.
-- =============================================================================
\set ON_ERROR_STOP on
\pset border 2

-- 1. hierarchy --------------------------------------------------------------
INSERT INTO org.program (program_id, name, description) VALUES
  ('E4D', 'GIZ Employment for Development', 'Livelihoods programme; Tracer II is one of its follow-up surveys')
ON CONFLICT (program_id) DO NOTHING;
INSERT INTO org.project (project_id, program_id, name, start_year, end_year, description) VALUES
  ('OLAM-LI', 'E4D', 'IITA–Olam livelihoods improvement (Sironko & Bulambuli)', 2023, 2026, 'Coffee GAP, youth farm services, nutrition crops')
ON CONFLICT (project_id) DO NOTHING;

-- 2. the form ---------------------------------------------------------------
INSERT INTO kobo.asset (asset_uid, survey_code, title, vocab_version, project_id) VALUES
  ('aTRACERIIssv000000000001', 'TR2', 'Tracer II — livelihoods follow-up (built from SSV blocks)', '1.2', 'OLAM-LI')
ON CONFLICT (asset_uid) DO UPDATE SET project_id = EXCLUDED.project_id, title = EXCLUDED.title;

-- 3. the interview ----------------------------------------------------------
\set json `cat library/examples/tracer_ii_example_submission.json`
INSERT INTO kobo.submission (asset_uid, sub_id, data)
VALUES ('aTRACERIIssv000000000001', 501, :'json'::jsonb)
ON CONFLICT (asset_uid, sub_id) DO UPDATE SET data = EXCLUDED.data, fetched_at = now();

-- 4. the crosswalk as data ----------------------------------------------------
TRUNCATE ssv.crosswalk;
\copy ssv.crosswalk FROM 'crosswalk.csv' CSV HEADER

-- a target so the KPI row gets a status
INSERT INTO org.kpi_target (kpi_id, level, entity_id, year, target) VALUES
  ('KPI 6', 'project', 'OLAM-LI', 2026, 1)
ON CONFLICT DO NOTHING;

-- 5. what the warehouse makes of it ------------------------------------------
\echo
\echo '--- spine (generated columns on kobo.submission)'
SELECT sub_id, submitted_at, enum_id, consent, adm1, adm2, rsp_key, rsp_sex
FROM kobo.submission WHERE asset_uid = 'aTRACERIIssv000000000001';

\echo '--- ssv.v_rsp'
SELECT rsp_key, rsp_sex, rsp_age, rsp_marital, rsp_farmer_type, rsp_recontact FROM ssv.v_rsp WHERE survey_code = 'TR2';
\echo '--- ssv.v_frm and the livestock repeat'
SELECT frm_land_cultivated, frm_land_unit, frm_crops, frm_livestock_n FROM ssv.v_frm WHERE survey_code = 'TR2';
SELECT repeat_index, lvstk_species, lvstk_n FROM ssv.v_frm_frm_livestock WHERE survey_code = 'TR2' ORDER BY repeat_index;
\echo '--- ssv.v_eco'
SELECT eco_rev_product_12m, eco_income_sources, eco_share_ag_12m, eco_expenditure_1w, eco_incuse FROM ssv.v_eco WHERE survey_code = 'TR2';
\echo '--- ssv.v_exp, v_out, v_use, v_fsn'
SELECT exp_training_named FROM ssv.v_exp WHERE survey_code = 'TR2';
SELECT out_impact_income, out_impact_food FROM ssv.v_out WHERE survey_code = 'TR2';
SELECT use_paid_service, use_paid_service_amount FROM ssv.v_use WHERE survey_code = 'TR2';
SELECT fsn_hunger_months, fsn_hdds FROM ssv.v_fsn WHERE survey_code = 'TR2';

\echo '--- drift report (checks.sql #1) for TR2: expected = exactly the study extensions'
\pset border 1
SELECT l.kobo_path, count(*) AS n, min(l.raw_value) AS example_value
FROM ssv.answers_long l
LEFT JOIN ssv.crosswalk c ON c.kobo_path = l.kobo_path OR c.repeat_group = l.kobo_path
WHERE c.kobo_path IS NULL AND l.survey_code = 'TR2'
GROUP BY 1 ORDER BY 1;

\echo '--- reaching an extension straight from the raw record'
SELECT rsp_key,
       ssv.num(data, 'hhd/hhd_age_15_24')       AS youth_15_24,
       ssv.yn(data,  'out/out_pha_clean_store')  AS clean_store,
       ssv.multi(data, 'kno/kno_media_gap')        AS gap_messages
FROM kobo.submission WHERE asset_uid = 'aTRACERIIssv000000000001';

\echo '--- KPI layer: the interview counts as one trained partner (KPI 6) at all three levels'
\pset border 2
SELECT level, program, project, year, kpi_id, kpi_name, value, target, status
FROM ssv.kpi_dashboard
WHERE program_id = 'E4D' OR (level = 'institution' AND kpi_id IN ('KPI 6', 'KPI 6a'))
ORDER BY level, kpi_id;

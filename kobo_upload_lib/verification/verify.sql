-- SSV v1.2 deployment: warehouse checks.
-- Run after step 3, with the settings loaded:
--   psql "$PG_DSN" -f verification/verify.sql
-- Each query says what a correct installation shows. Nothing here changes the database.

\echo '1. Crosswalk loaded (expect 340)'
SELECT count(*) AS crosswalk_rows FROM ssv.crosswalk;

\echo '2. KPI registry (expect 24)'
SELECT count(*) AS kpis FROM org.kpi;

\echo '3. Submissions per registered project (expect CAS 1820; the three SEV projects 6, 1 and 1)'
SELECT a.survey_code, a.title, count(s.*) AS submissions
FROM kobo.asset a LEFT JOIN kobo.submission s USING (asset_uid)
GROUP BY 1, 2 ORDER BY 1, 2;

\echo '4. Latest reconcile per project (expect ok = true on every row)'
SELECT asset_uid, checked_at, source_count, warehouse_count, ok FROM kobo.reconcile_status ORDER BY asset_uid;

\echo '5. Events and participants (expect 8 events, 23 participants)'
SELECT (SELECT count(*) FROM ssv.v_evt) AS events,
       (SELECT count(*) FROM ssv.v_evt_evt_participants) AS participants;

\echo '6. Participants by project (expect GLR 7, Mozambique 7, RUNRES 9)'
SELECT a.title, count(*) AS participants
FROM ssv.v_evt_evt_participants p JOIN kobo.asset a USING (asset_uid)
GROUP BY 1 ORDER BY 1;

\echo '7. Plot visits (expect 1820): module views hold only the submissions that use the module'
SELECT count(*) AS plot_visits FROM ssv.v_trl;

\echo '8. Version stamp (expect 1.2.0 on every record)'
SELECT ssv.txt(data, 'adm/adm_ssv_version') AS ssv_version, count(*) FROM kobo.submission GROUP BY 1;

\echo '9. Core-field gaps per form (see verification/README.md for what to expect)'
SELECT g.survey_code, a.title, g.submissions, g.no_respondent_id, g.no_region, g.no_sex, g.no_consent, g.exempt
FROM ssv.core_gaps g JOIN kobo.asset a USING (asset_uid) ORDER BY 1, 2;

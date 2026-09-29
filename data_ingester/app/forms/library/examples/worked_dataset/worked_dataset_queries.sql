-- =============================================================================
-- Reading the KPI numbers in the worked dataset
--
-- Run after worked_dataset_load.sql:
--   psql "$PG_DSN" -f library/examples/worked_dataset/worked_dataset_queries.sql
--
-- Each block shows one thing the KPI layer is designed to get right, with the
-- respondent rows that produce the number next to the number itself.
-- =============================================================================
\pset border 2

\echo
\echo '=== 0. What was loaded: three forms, 135 interviews, six refusals'
SELECT a.survey_code, a.project_id, count(*) AS interviews,
       count(*) FILTER (WHERE s.consent)     AS consented,
       count(*) FILTER (WHERE NOT s.consent) AS refused,
       min(s.submitted_at)::date AS first, max(s.submitted_at)::date AS last
FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
GROUP BY 1, 2 ORDER BY 2;

\echo
\echo '=== 1. Dedup: the BXW program counts people, not interviews'
\echo '    13 farmer promoters were interviewed in both BXW projects (same rsp_program_id).'
\echo '    Project counts add to 78; the program count is 65 because COUNT(DISTINCT rsp_key)'
\echo '    runs over respondent rows at program grain instead of summing project values.'
SELECT level, coalesce(project_id, '(program)') AS entity, numerator AS trained_people
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 6' AND program_id = 'BXW' AND year = 2026
ORDER BY level DESC, project_id;

\echo '    ... and here are the 13 people counted once. Same key, two forms:'
SELECT b.rsp_key, ae.survey_code AS in_form_1, ac.survey_code AS in_form_2,
       ssv.txt(e.data, 'rsp/rsp_name') AS name_as_recorded_in_ef2,
       ssv.txt(c.data, 'rsp/rsp_role') AS role_in_cb
FROM (SELECT rsp_key FROM kobo.submission WHERE consent GROUP BY rsp_key HAVING count(DISTINCT asset_uid) > 1) b
JOIN kobo.submission e ON e.rsp_key = b.rsp_key JOIN kobo.asset ae ON ae.asset_uid = e.asset_uid AND ae.survey_code = 'EF2'
JOIN kobo.submission c ON c.rsp_key = b.rsp_key JOIN kobo.asset ac ON ac.asset_uid = c.asset_uid AND ac.survey_code = 'CB'
ORDER BY 1;

\echo '    The wrong answer, for comparison — summing project values:'
SELECT sum(numerator) AS naive_program_total
FROM ssv.kpi_dashboard WHERE kpi_id = 'KPI 6' AND program_id = 'BXW' AND level = 'project' AND year = 2026;

\echo
\echo '=== 2. Percentages: recomputed at every level, never averaged'
\echo '    KPI 6a (% of trained partners who are female). The program share is 25/65,'
\echo '    not the mean of the two project shares.'
SELECT level, coalesce(project_id, '(program)') AS entity,
       numerator AS female, denominator AS trained, value AS pct_female
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 6a' AND program_id = 'BXW' AND year = 2026
ORDER BY level DESC, project_id;
SELECT round(avg(value), 1) AS mean_of_project_shares_WRONG
FROM ssv.kpi_dashboard WHERE kpi_id = 'KPI 6a' AND program_id = 'BXW' AND level = 'project' AND year = 2026;

\echo
\echo '=== 3. Consent: refusals are in the spine, and nowhere else'
SELECT a.survey_code, s.sub_id, s.consent, s.rsp_key,
       ssv.txt(s.data, 'adm/adm_consent_decline') AS reason
FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
WHERE s.consent = false ORDER BY 1, 2;
\echo '    The KPI base view (what every survey KPI is computed from) has no such rows:'
SELECT count(*) AS rows_in_kpi_base, count(*) FILTER (WHERE rsp_key IS NULL) AS without_key
FROM ssv.kpi_survey_base;

\echo
\echo '=== 4. Targets and status: the three colours'
SELECT k.sort_order, d.kpi_id, d.level, coalesce(d.project_id, d.program_id, 'IITA') AS entity,
       d.value, d.target, round(100.0 * d.value / d.target, 1) AS pct_of_target, d.status
FROM ssv.kpi_dashboard d JOIN org.kpi k USING (kpi_id)
WHERE d.target IS NOT NULL AND d.year = 2026
ORDER BY d.status, k.sort_order, d.level;

\echo
\echo '=== 5. A number that is not a finding: KPI 12 for the Tracer project is 0'
\echo '    Tracer II never asks use_ever_own, so no respondent can be an adopter.'
\echo '    The layer cannot tell "measured, none" from "not measured" — check coverage'
\echo '    before reading a zero:'
SELECT a.survey_code,
       count(*) FILTER (WHERE s.data ? 'use/use_ever_own')   AS carries_use_ever_own,
       count(*) FILTER (WHERE s.data ? 'exp/exp_registered') AS carries_exp_registered,
       count(*) FILTER (WHERE s.data ? 'exp/exp_training_named') AS carries_training_named
FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
WHERE s.consent GROUP BY 1 ORDER BY 1;

\echo
\echo '=== 6. From one interview to the dashboard: pick any trained female EF2 farmer'
WITH one AS (
  SELECT s.rsp_key, s.rsp_sex, ssv.txt(s.data, 'rsp/rsp_name') AS name,
         ssv.yn(s.data, 'exp/exp_registered') AS registered, ssv.yn(s.data, 'use/use_ever_own') AS adopter,
         ssv.num(s.data, 'use/use_freq') AS use_freq
  FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
  WHERE a.survey_code = 'EF2' AND s.consent AND s.rsp_sex = 'female' AND ssv.yn(s.data, 'exp/exp_registered')
  ORDER BY s.sub_id LIMIT 1)
SELECT one.*,
       'counts 1 in KPI 6 and in KPI 6a numerator at project BXW-APP, program BXW, institution' AS contributes,
       CASE WHEN adopter THEN 'and 1 in KPI 12' ELSE 'not in KPI 12' END AS kpi12,
       CASE WHEN use_freq >= 5 THEN 'and 1 in KPI 12s' ELSE 'not in KPI 12s (use_freq < 5)' END AS kpi12s
FROM one;

\echo
\echo '=== 7. Drift: two forms clean, one with its study extensions'
SELECT a.survey_code, count(DISTINCT l.kobo_path) FILTER (WHERE c.kobo_path IS NULL) AS unmapped_paths
FROM kobo.asset a
JOIN ssv.answers_long l ON l.asset_uid = a.asset_uid
LEFT JOIN ssv.crosswalk c ON c.kobo_path = l.kobo_path OR c.repeat_group = l.kobo_path
GROUP BY 1 ORDER BY 1;

\echo
\echo '=== 8. The canonical views work across forms: one query, three surveys'
SELECT v.survey_code, count(*) AS n, round(avg(v.rsp_age), 1) AS mean_age,
       round(100.0 * count(*) FILTER (WHERE v.rsp_sex = 'female') / count(*), 1) AS pct_female
FROM ssv.v_rsp v JOIN kobo.submission s USING (asset_uid, sub_id)
WHERE s.consent GROUP BY 1 ORDER BY 1;
SELECT lvstk_species, count(*) AS households, sum(lvstk_n) AS animals
FROM ssv.v_frm_frm_livestock GROUP BY 1 ORDER BY 3 DESC;

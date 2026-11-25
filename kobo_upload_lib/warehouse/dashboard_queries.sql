-- =============================================================================
-- dashboard_queries.sql — demonstration queries for the three-level KPI model
-- Run after: schema.sql, org_schema.sql, generate_dashboard_dataset.py
-- ssv.kpi_dashboard is the single query surface for all of them.
-- =============================================================================

-- 1. THE EXECUTIVE VIEW: every KPI at institution level for a year
SELECT category, kpi_id, kpi_name, value, unit, target, status
FROM ssv.kpi_dashboard
WHERE level = 'institution' AND year = 2024
ORDER BY category, kpi_id;

-- 2. DRILL-DOWN: one KPI, institution -> programs -> projects
SELECT level, coalesce(project, program, 'INSTITUTION') AS entity, value::int
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 12' AND year = 2024
ORDER BY level DESC, value DESC;

-- 3. TREND: a KPI over the years at any level
SELECT year, value::int AS adopters, target, status
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 12' AND level = 'institution'
ORDER BY year;

-- 4. PROGRAM COMPARISON for one KPI-year
SELECT program, value::int
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 6' AND level = 'program' AND year = 2024
ORDER BY value DESC;

-- 5. UNDERPERFORMERS: projects whose value declined vs the previous year
SELECT d.project, d.year, d.value::int, prev.value::int AS prev_value
FROM ssv.kpi_dashboard d
JOIN ssv.kpi_dashboard prev
  ON prev.kpi_id = d.kpi_id AND prev.level = 'project'
 AND prev.project_id = d.project_id AND prev.year = d.year - 1
WHERE d.kpi_id = 'KPI 12' AND d.level = 'project' AND d.value < prev.value
ORDER BY d.year, d.project;

-- 6. NO-DOUBLE-COUNTING PROOF (Framework §6.2): at program grain, distinct
--    respondents < sum of the program's project counts whenever people
--    participate in more than one project.
SELECT s.program_id,
       s.year,
       sum(s.value) FILTER (WHERE s.level = 'project')::int AS sum_of_projects,
       max(s.value) FILTER (WHERE s.level = 'program')::int AS program_distinct
FROM ssv.kpi_survey_values s
WHERE s.kpi_id = 'KPI 6' AND s.program_id IS NOT NULL
GROUP BY 1, 2
HAVING sum(s.value) FILTER (WHERE s.level = 'project')
     > max(s.value) FILTER (WHERE s.level = 'program')
ORDER BY 1, 2;

-- 7. PERCENTAGE KPIs RECOMPUTED, NEVER AVERAGED: female share at each level
SELECT level, coalesce(project, program, 'INSTITUTION') AS entity,
       numerator::int AS female, denominator::int AS total, value AS pct_female
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 6a' AND year = 2024
ORDER BY level DESC, value DESC
LIMIT 12;

-- 8. SEX-DISAGGREGATED DRILL FROM A KPI TO SOURCE RECORDS: the audit path.
--    Pick a program-year cell off the dashboard, land on the raw submissions.
SELECT s.asset_uid, s.sub_id, s.rsp_key, s.rsp_sex, s.submitted_at
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN org.project p ON p.project_id = a.project_id
WHERE p.program_id = 'DEX'
  AND extract(year FROM s.interviewed_at) = 2024
  AND ssv.yn(s.data, 'use/use_ever_own')
LIMIT 10;

-- 9. SURVEY vs ADMIN SOURCE MIX at institution level
SELECT source, count(*) AS kpi_year_cells
FROM ssv.kpi_dashboard
WHERE level = 'institution'
GROUP BY source;

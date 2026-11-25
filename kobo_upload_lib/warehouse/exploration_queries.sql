-- =============================================================================
-- exploration_queries.sql — additional analytical queries for the KPI
-- dashboard dataset, beyond the core demonstrations in dashboard_queries.sql.
--
-- Run after: schema.sql, org_schema.sql, generate_dashboard_dataset.py.
-- Each query exists because the dataset generator deliberately planted
-- something for it to find.
-- =============================================================================

-- 1. SEX-DISAGGREGATED ADOPTION BY PROGRAM — the KPI 6a pattern applied to
--    KPI 12: distinct adopters split by sex, per program. The building block
--    for any "% female" widget; recompute shares from these counts, never
--    average per-project percentages.
SELECT p.program_id, s.rsp_sex, count(DISTINCT s.rsp_key) AS adopters
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN org.project p ON p.project_id = a.project_id
WHERE ssv.yn(s.data, 'use/use_ever_own')
GROUP BY 1, 2 ORDER BY 1, 2;

-- 2. CONTROL vs INTERVENTION ARMS — the generator assigns arms at random, so
--    adoption should NOT differ meaningfully here; a near-equal split is the
--    correct finding. Kept as the comparison every dashboard needs ready for
--    real data, where the difference is the point.
SELECT study_arm,
       round(avg(ssv.yn(data, 'use/use_ever_own')::int) * 100, 1) AS pct_adopters
FROM kobo.submission
WHERE study_arm IS NOT NULL AND consent
GROUP BY 1;

-- 3. PANEL BEHAVIOR — new vs returning respondents per project-year.
--    Exercises the stable respondent keys (partial panel): each project-year
--    splits into first-time participants and people seen in an earlier year.
--    Shown for the DEX program; drop the LIKE filter for all projects.
WITH first_seen AS (
  SELECT a.project_id, s.rsp_key,
         min(extract(year FROM s.interviewed_at))::int AS cohort_year
  FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
  WHERE a.project_id IS NOT NULL GROUP BY 1, 2)
SELECT a.project_id, extract(year FROM s.interviewed_at)::int AS year,
       count(DISTINCT s.rsp_key) FILTER
         (WHERE f.cohort_year = extract(year FROM s.interviewed_at)) AS new_respondents,
       count(DISTINCT s.rsp_key) FILTER
         (WHERE f.cohort_year < extract(year FROM s.interviewed_at)) AS returning
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN first_seen f ON f.project_id = a.project_id AND f.rsp_key = s.rsp_key
WHERE a.project_id LIKE 'DEX%'
GROUP BY 1, 2 ORDER BY 1, 2;

-- 4. WHO ARE THE DOUBLE-COUNTED PEOPLE? — names the respondents active in
--    two projects of the same program: the individuals behind the
--    no-double-counting proof (dashboard_queries.sql #6). Program-level
--    COUNT(DISTINCT rsp_key) counts each of them once.
SELECT p.program_id, s.rsp_key, array_agg(DISTINCT p.project_id) AS projects
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN org.project p ON p.project_id = a.project_id
GROUP BY 1, 2 HAVING count(DISTINCT p.project_id) > 1
LIMIT 10;

-- 5. PERCEPTION TRACKS ADOPTION — the generator ties perceived usefulness
--    (per_useful_ext, S4) to each project's adoption rate, so project-level
--    averages should correlate visibly with adopter counts. A sanity check
--    on the synthetic data, and the shape of an outcome-vs-perception
--    scatter widget.
SELECT d.project_id, d.value::int AS adopters,
       round(avg(u.per_useful_ext), 2) AS avg_usefulness
FROM ssv.kpi_dashboard d
JOIN kobo.asset a ON a.project_id = d.project_id
JOIN ssv.v_per u ON u.asset_uid = a.asset_uid
WHERE d.kpi_id = 'KPI 12' AND d.level = 'project' AND d.year = 2024
  AND extract(year FROM u.interviewed_at) = 2024
GROUP BY 1, 2 ORDER BY 3 DESC;

-- 6. CUMULATIVE REACH — distinct people ever reached per program up to each
--    year: the shape a "cumulative since 2020" dashboard widget needs.
--    Distinct-over-window, so a person surveyed in three years counts once.
SELECT p.program_id, y.year,
       count(DISTINCT s.rsp_key) FILTER
         (WHERE extract(year FROM s.interviewed_at) <= y.year) AS cum_reached
FROM generate_series(2020, 2024) AS y(year)
CROSS JOIN kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN org.project p ON p.project_id = a.project_id
GROUP BY 1, 2 ORDER BY 1, 2;

-- 7. KPI 6a TREND AT INSTITUTION LEVEL WITH TARGET — female share of trained
--    partners over the years, numerator and denominator shown so the
--    recomputed percentage is auditable, with target and traffic-light
--    status from org.kpi_target.
SELECT year, numerator::int AS female, denominator::int AS total,
       value AS pct, target, status
FROM ssv.kpi_dashboard
WHERE kpi_id = 'KPI 6a' AND level = 'institution'
ORDER BY year;

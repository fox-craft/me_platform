-- =============================================================================
-- 0008_views_pub.sql — publication KPI views (KPIs 1–3)
--
-- From research-outputs-poc/pub_schema.sql: pub.counted_paper (document type
-- and index policy in one place), pub.kpi_base (paper × matched staff ×
-- assignment in force at mid-year), pub.irs_fte (KPI 2 denominator),
-- pub.kpi_values (three levels), pub.data_status. The walkthrough's D1 views
-- of the same names are the SQLite translation of these; fixtures/expected.json
-- is the parity oracle (tests/acceptance/test_d5_engine.py).
-- =============================================================================
-- Papers that count: document type and index policy live here, in one place.
CREATE OR REPLACE VIEW pub.counted_paper AS
SELECT r.wos_uid, r.pub_year AS year, r.doi, r.journal, r.issn, r.eissn, r.doc_type,
       j.jif
FROM pub.record r
LEFT JOIN pub.journal_metric j
       ON j.jcr_year = r.pub_year AND j.issn IN (r.issn, r.eissn)
WHERE r.doc_type IN ('Article', 'Review')
  AND r.indices && ARRAY['WOS.SCI', 'WOS.SSCI', 'WOS.AHCI', 'WOS.ESCI'];

-- One row per (paper, matched staff member, program, project) using the
-- assignment in force at mid publication year. A matched staff member with
-- no assignment for that year still yields one row with NULL program/project
-- (counts at institution level; shows in data-status as unattributed).
CREATE OR REPLACE VIEW pub.kpi_base AS
SELECT p.wos_uid, p.year, p.jif, m.staff_id, s.is_irs,
       a.program_id, a.project_id,
       s.employed_to IS NOT NULL AND make_date(p.year, 7, 1) > s.employed_to AS after_departure
FROM pub.counted_paper p
JOIN pub.author_match m USING (wos_uid)
JOIN org.staff s USING (staff_id)
LEFT JOIN org.staff_assignment a
       ON a.staff_id = s.staff_id
      AND make_date(p.year, 7, 1) BETWEEN a.from_date AND coalesce(a.to_date, DATE '9999-12-31');

-- IRS FTE-years per level and year: the fraction of each year each IRS member
-- was employed (institution) or assigned (program / project).
CREATE OR REPLACE VIEW pub.irs_fte AS
WITH yrs AS (SELECT generate_series(2019, extract(year FROM now())::int) AS year),
emp AS (   -- institution grain: employment overlap with the year
  SELECT y.year, s.staff_id,
         greatest(0, (least(coalesce(s.employed_to, DATE '9999-12-31'), make_date(y.year, 12, 31))
                      - greatest(s.employed_from, make_date(y.year, 1, 1)) + 1)) / 365.0 AS fte
  FROM org.staff s CROSS JOIN yrs y WHERE s.is_irs
), asg AS (   -- program / project grain: assignment overlap x fte share
  SELECT y.year, a.staff_id, a.program_id, a.project_id,
         a.fte * greatest(0, (least(coalesce(a.to_date, DATE '9999-12-31'), make_date(y.year, 12, 31))
                              - greatest(a.from_date, make_date(y.year, 1, 1)) + 1)) / 365.0 AS fte
  FROM org.staff_assignment a JOIN org.staff s USING (staff_id) CROSS JOIN yrs y WHERE s.is_irs
)
SELECT 'institution' AS level, NULL::text AS program_id, NULL::text AS project_id, year, round(sum(fte), 2) AS fte_years FROM emp GROUP BY year
UNION ALL
SELECT 'program', program_id, NULL, year, round(sum(fte), 2) FROM asg GROUP BY program_id, year
UNION ALL
SELECT 'project', program_id, project_id, year, round(sum(fte), 2) FROM asg WHERE project_id IS NOT NULL GROUP BY program_id, project_id, year;

-- KPI 1-3 at the three levels: papers counted distinct at each grain; KPI 2 as
-- a ratio recomputed from its own numerator and denominator.
CREATE OR REPLACE VIEW pub.kpi_values AS
WITH agg AS (
  SELECT CASE WHEN GROUPING(project_id) = 0 THEN 'project'
              WHEN GROUPING(program_id) = 0 THEN 'program' ELSE 'institution' END AS level,
         program_id, project_id, year,
         count(DISTINCT wos_uid)                            AS papers,
         count(DISTINCT wos_uid) FILTER (WHERE jif > 10)   AS papers_high_jif
  FROM pub.kpi_base
  GROUP BY GROUPING SETS ((program_id, project_id, year), (program_id, year), (year))
),
lv AS (  -- drop the NULL-program / NULL-project rows the grouping produces for unattributed papers
  SELECT * FROM agg
  WHERE NOT (level = 'project' AND project_id IS NULL) AND NOT (level = 'program' AND program_id IS NULL)
)
SELECT lv.level, lv.program_id, lv.project_id, lv.year, 'KPI 1' AS kpi_id,
       lv.papers::numeric AS numerator, NULL::numeric AS denominator, lv.papers::numeric AS value
FROM lv
UNION ALL
SELECT lv.level, lv.program_id, lv.project_id, lv.year, 'KPI 2',
       lv.papers, f.fte_years, round(lv.papers / nullif(f.fte_years, 0), 2)
FROM lv
LEFT JOIN pub.irs_fte f ON f.level = lv.level AND f.year = lv.year
      AND f.program_id IS NOT DISTINCT FROM lv.program_id AND f.project_id IS NOT DISTINCT FROM lv.project_id
UNION ALL
SELECT lv.level, lv.program_id, lv.project_id, lv.year, 'KPI 3',
       lv.papers_high_jif, NULL, lv.papers_high_jif
FROM lv;

-- Data-status: the four numbers that sit beside KPI 1-3
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW pub.data_status AS
SELECT p.year,
       count(DISTINCT p.wos_uid)                                                     AS papers_retrieved,
       count(DISTINCT p.wos_uid) FILTER (WHERE m.wos_uid IS NULL)                    AS papers_without_matched_author,
       (SELECT count(*) FROM pub.paper_author pa
          LEFT JOIN pub.author_match am USING (wos_uid, seq)
          LEFT JOIN pub.review_queue rq ON rq.wos_uid = pa.wos_uid AND rq.seq = pa.seq AND rq.status = 'not_staff'
          WHERE pa.is_iita AND am.wos_uid IS NULL AND rq.wos_uid IS NULL AND pa.pub_year = p.year) AS iita_authors_unmatched,
       count(DISTINCT p.wos_uid) FILTER (WHERE b.program_id IS NULL AND m.wos_uid IS NOT NULL) AS papers_unattributed_to_program,
       count(DISTINCT p.wos_uid) FILTER (WHERE p.jif IS NULL)                        AS papers_without_jif,
       count(DISTINCT p.wos_uid) FILTER (WHERE b.after_departure)                    AS papers_by_former_staff
FROM pub.counted_paper p
LEFT JOIN pub.author_match m USING (wos_uid)
LEFT JOIN pub.kpi_base b ON b.wos_uid = p.wos_uid AND b.staff_id = m.staff_id
GROUP BY p.year ORDER BY p.year;

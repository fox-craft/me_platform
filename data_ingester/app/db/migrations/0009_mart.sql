-- =============================================================================
-- 0009_mart.sql — feed KPI values, the unified dashboard surface, the mart,
--                 and the staging monitor
--
-- * ssv.kpi_feed_values   register-feed KPIs (4, 4a, 5, 5a, 7, 7a, 8–20) at
--                         project / program / institution grain, each with
--                         the method declared in org.kpi.agg_rule
-- * ssv.kpi_admin_values  typed totals (org_schema.sql, unchanged)
-- * ssv.kpi_dashboard     ONE surface: each KPI is served by the door
--                         org.kpi.source names (survey | publication | feed |
--                         admin), so no KPI appears twice
-- * mart.*                star-schema views in the shape openapi.yaml expects
-- * stg.v_batch_status    the deliverable-4 monitor
--
-- These views are the live basis. The Python engine (me_platform.engine)
-- materialises the same figures into kpi.project_contribution /
-- kpi.program_result / kpi.kpi_value with per-record drill-down and approval
-- state; mart.fact_kpi_result reads the engine tables when they exist for a
-- period and falls back to these views otherwise.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS mart;

-- -----------------------------------------------------------------------------
-- Feed KPI values. One CTE per source table produces rows at the finest grain
-- (program, project, year, entity, numerator flag…); the final SELECT rolls up
-- with GROUPING SETS. project_id NULL rows are dropped at project level
-- (program-owned records have no project grain).
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_feed_values AS
WITH
lvl AS (   -- helper to name the grouping level
  SELECT 0 AS dummy
),
-- KPI 4 / 4a students enrolled; KPI 5 / 5a theses accepted
student_enrol AS (
  SELECT program_id, project_id, extract(year FROM enrolled_on)::int AS year,
         source_record_id AS entity, (sex = 'female') AS is_f
  FROM feed.student
),
student_thesis AS (
  SELECT program_id, project_id, extract(year FROM thesis_accepted_on)::int AS year,
         source_record_id AS entity, (sex = 'female') AS is_f
  FROM feed.student WHERE thesis_accepted_on IS NOT NULL
),
-- KPI 7 / 7a national scientists trained (register door)
trained AS (
  SELECT program_id, project_id, extract(year FROM course_date)::int AS year,
         attendee_hash AS entity, (sex = 'female') AS is_f
  FROM feed.training_attendance WHERE attendee_role = 'national_scientist'
),
-- KPI 8 varieties released (dedup by variety_id)
released AS (
  SELECT program_id, project_id, extract(year FROM released_on)::int AS year, variety_id AS entity
  FROM feed.variety_release
),
-- KPI 9 weighted average genetic gain
gain AS (
  SELECT program_id, project_id, year, gain_pct * trial_count AS wx, trial_count AS w
  FROM feed.genetic_gain
),
-- KPI 10 latest validated compliance on or before year end
years AS (SELECT generate_series(2019, extract(year FROM now())::int) AS year),
compliance AS (
  SELECT DISTINCT ON (g.program_id, y.year) g.program_id, NULL::text AS project_id, y.year, g.compliance_pct
  FROM years y JOIN feed.genebank_assessment g
    ON g.validated AND g.assessed_on <= make_date(y.year, 12, 31)
  ORDER BY g.program_id, y.year, g.assessed_on DESC
),
-- KPI 11 catalogued innovations; KPI 12 adopted innovations
catalogued AS (
  SELECT program_id, project_id, extract(year FROM catalogued_on)::int AS year, innovation_id AS entity
  FROM feed.taat_catalogue
),
adopted AS (
  SELECT program_id, project_id, extract(year FROM adopted_on)::int AS year, innovation_id AS entity
  FROM feed.innovation_adoption
),
-- KPI 13 ARI collaborations; KPI 14 active scaling-partner collaborations
collab AS (
  SELECT c.program_id, c.project_id, y.year, c.partner_type,
         CASE WHEN c.partner_type = 'ari' THEN c.partner_org_id ELSE c.source_record_id END AS entity
  FROM feed.collaboration c JOIN years y
    ON c.start_date <= make_date(y.year, 12, 31)
   AND coalesce(c.end_date, DATE '9999-12-31') >= make_date(y.year, 1, 1)
),
-- KPI 15 / 16 / 17 engagements
eng AS (
  SELECT program_id, project_id, extract(year FROM occurred_on)::int AS year, engagement_type,
         coalesce(event_id, source_record_id) AS entity
  FROM feed.engagement
),
-- KPI 18 / 19 / 20 approved proposals
prop AS (
  SELECT program_id, project_id, extract(year FROM coalesce(decided_on, submitted_on))::int AS year,
         has_gysi, has_climate, has_nutrition
  FROM feed.proposal WHERE status = 'approved'
),
agg AS (
  SELECT kpi_id, level, program_id, project_id, year, numerator, denominator FROM (
    -- distinct-count family --------------------------------------------------
    SELECT 'KPI 4' AS kpi_id, l.level, l.program_id, l.project_id, l.year,
           count(DISTINCT entity)::numeric AS numerator, NULL::numeric AS denominator
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM student_enrol GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 4a', l.level, l.program_id, l.project_id, l.year,
           count(DISTINCT entity) FILTER (WHERE is_f)::numeric, count(DISTINCT entity)::numeric
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity, bool_or(is_f) AS is_f
          FROM student_enrol GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 5', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM student_thesis GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 5a', l.level, l.program_id, l.project_id, l.year,
           count(DISTINCT entity) FILTER (WHERE is_f)::numeric, count(DISTINCT entity)::numeric
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity, bool_or(is_f) AS is_f
          FROM student_thesis GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 7', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM trained GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 7a', l.level, l.program_id, l.project_id, l.year,
           count(DISTINCT entity) FILTER (WHERE is_f)::numeric, count(DISTINCT entity)::numeric
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity, bool_or(is_f) AS is_f
          FROM trained GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 8', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM released GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 11', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM catalogued GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 12', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM adopted GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 13', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM collab WHERE partner_type = 'ari'
          GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 14', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM collab WHERE partner_type = 'scaling_partner'
          GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    UNION ALL
    SELECT 'KPI 17', l.level, l.program_id, l.project_id, l.year, count(DISTINCT entity)::numeric, NULL
    FROM (SELECT CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END AS level,
                 program_id, project_id, year, entity
          FROM eng WHERE engagement_type = 'policy_engagement'
          GROUP BY GROUPING SETS ((program_id, project_id, year, entity), (program_id, year, entity), (year, entity))) l
    GROUP BY 1,2,3,4,5
    -- sum family ---------------------------------------------------------------
    UNION ALL
    SELECT CASE engagement_type WHEN 'award' THEN 'KPI 15' ELSE 'KPI 16' END,
           CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END,
           program_id, project_id, year, count(*)::numeric, NULL
    FROM eng WHERE engagement_type IN ('award','invitation')
    GROUP BY GROUPING SETS ((engagement_type, program_id, project_id, year), (engagement_type, program_id, year), (engagement_type, year))
    -- weighted average --------------------------------------------------------
    UNION ALL
    SELECT 'KPI 9',
           CASE WHEN GROUPING(project_id)=0 THEN 'project' WHEN GROUPING(program_id)=0 THEN 'program' ELSE 'institution' END,
           program_id, project_id, year, sum(wx), sum(w)
    FROM gain GROUP BY GROUPING SETS ((program_id, project_id, year), (program_id, year), (year))
    -- latest status -----------------------------------------------------------
    UNION ALL
    -- the genebank is an IITA unit, not a program: its assessments carry no program_id and count at institution level only
    SELECT 'KPI 10', 'program', program_id, NULL, year, compliance_pct, NULL FROM compliance WHERE program_id IS NOT NULL
    UNION ALL
    SELECT 'KPI 10', 'institution', NULL, NULL, year, min(compliance_pct), NULL FROM compliance GROUP BY year
    -- percentages over one denominator ----------------------------------------
    UNION ALL
    SELECT k.kpi_id,
           CASE WHEN GROUPING(p.project_id)=0 THEN 'project' WHEN GROUPING(p.program_id)=0 THEN 'program' ELSE 'institution' END,
           p.program_id, p.project_id, p.year,
           count(*) FILTER (WHERE CASE k.kpi_id WHEN 'KPI 18' THEN p.has_gysi WHEN 'KPI 19' THEN p.has_climate ELSE p.has_nutrition END)::numeric,
           count(*)::numeric
    FROM prop p CROSS JOIN (VALUES ('KPI 18'), ('KPI 19'), ('KPI 20')) k(kpi_id)
    GROUP BY GROUPING SETS ((k.kpi_id, p.program_id, p.project_id, p.year), (k.kpi_id, p.program_id, p.year), (k.kpi_id, p.year))
  ) u
  WHERE NOT (level = 'project' AND project_id IS NULL)
    AND NOT (level = 'program' AND program_id IS NULL)
)
SELECT a.level, a.program_id, a.project_id, a.year, a.kpi_id, a.numerator, a.denominator,
       CASE k.agg_rule
         WHEN 'percentage'       THEN round(100.0 * a.numerator / nullif(a.denominator, 0), 1)
         WHEN 'weighted_average' THEN round(a.numerator / nullif(a.denominator, 0), 2)
         ELSE a.numerator
       END AS value
FROM agg a JOIN org.kpi k USING (kpi_id);

-- -----------------------------------------------------------------------------
-- Admin values (org_schema.sql, unchanged)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_admin_values AS
WITH agg AS (
  SELECT
    CASE WHEN GROUPING(m.project_id) = 0 THEN 'project'
         WHEN GROUPING(m.program_id) = 0 THEN 'program'
         ELSE 'institution' END                       AS level,
    m.program_id, m.project_id, m.year, m.kpi_id,
    k.agg_rule,
    sum(m.numerator)   AS numerator,
    sum(m.denominator) AS denominator,
    avg(m.numerator)   AS avg_numerator,
    max(m.numerator)   AS latest_numerator
  FROM org.admin_metrics m
  JOIN org.kpi k USING (kpi_id)
  GROUP BY GROUPING SETS ((m.kpi_id, k.agg_rule, m.program_id, m.project_id, m.year),
                          (m.kpi_id, k.agg_rule, m.program_id, m.year),
                          (m.kpi_id, k.agg_rule, m.year))
)
SELECT level, program_id, project_id, year, kpi_id,
       numerator, denominator,
       CASE agg_rule
         WHEN 'percentage'    THEN round(100.0 * numerator / nullif(denominator, 0), 1)
         WHEN 'average'       THEN round(avg_numerator, 2)
         WHEN 'latest_status' THEN latest_numerator
         ELSE numerator
       END AS value
FROM agg
WHERE NOT (level = 'project' AND project_id IS NULL);

-- -----------------------------------------------------------------------------
-- The unified surface: each KPI served by the door org.kpi.source names
-- -----------------------------------------------------------------------------
DROP VIEW IF EXISTS ssv.kpi_dashboard CASCADE;
CREATE VIEW ssv.kpi_dashboard AS
SELECT k.sort_order, k.category, v.kpi_id, k.kpi_name, k.unit, k.source, k.agg_rule,
       v.level,
       coalesce(pr.name, v.program_id)  AS program,
       coalesce(pj.name, v.project_id)  AS project,
       v.program_id, v.project_id, v.year,
       v.numerator, v.denominator, v.value,
       t.target,
       CASE WHEN t.target IS NULL THEN 'no_target'
            WHEN v.value >= 0.9 * t.target THEN 'on_track'
            WHEN v.value >= 0.7 * t.target THEN 'attention_required'
            ELSE 'off_track' END AS status
FROM (
  SELECT s.level, s.program_id, s.project_id, s.year, s.kpi_id, s.numerator, s.denominator, s.value
  FROM ssv.kpi_survey_values s JOIN org.kpi k ON k.kpi_id = s.kpi_id AND k.source = 'survey'
  UNION ALL
  SELECT p.level, p.program_id, p.project_id, p.year, p.kpi_id, p.numerator, p.denominator, p.value
  FROM pub.kpi_values p JOIN org.kpi k ON k.kpi_id = p.kpi_id AND k.source = 'publication'
  UNION ALL
  SELECT f.level, f.program_id, f.project_id, f.year, f.kpi_id, f.numerator, f.denominator, f.value
  FROM ssv.kpi_feed_values f JOIN org.kpi k ON k.kpi_id = f.kpi_id AND k.source = 'feed'
  UNION ALL
  SELECT a.level, a.program_id, a.project_id, a.year, a.kpi_id, a.numerator, a.denominator, a.value
  FROM ssv.kpi_admin_values a JOIN org.kpi k ON k.kpi_id = a.kpi_id AND k.source = 'admin'
) v
JOIN org.kpi k USING (kpi_id)
LEFT JOIN org.program pr ON pr.program_id = v.program_id
LEFT JOIN org.project pj ON pj.project_id = v.project_id
LEFT JOIN org.kpi_target t
       ON t.kpi_id = v.kpi_id AND t.year = v.year AND t.level = v.level
      AND t.entity_id = coalesce(v.project_id, v.program_id, '*');

-- -----------------------------------------------------------------------------
-- Star schema (framework §9.2) in the shape openapi.yaml expects
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW mart.dim_program AS
SELECT program_id, name, description, parent_program_id, theme, program_type, validation_status, sort_order
FROM org.program;

CREATE OR REPLACE VIEW mart.dim_project AS
SELECT p.project_id, p.program_id, p.name, p.acronym, p.status, p.start_year, p.end_year,
       p.start_date, p.end_date, p.validation_status,
       (SELECT array_agg(country_code ORDER BY country_code) FROM org.project_country c WHERE c.project_id = p.project_id) AS country_codes,
       (SELECT h.hub_id FROM org.project_country c JOIN org.country co USING (country_code) JOIN org.hub h USING (hub_id)
         WHERE c.project_id = p.project_id GROUP BY h.hub_id ORDER BY count(*) DESC LIMIT 1) AS hub_id
FROM org.project p;

CREATE OR REPLACE VIEW mart.dim_kpi AS SELECT * FROM kpi.definition;
CREATE OR REPLACE VIEW mart.dim_time AS SELECT * FROM org.reporting_period;
CREATE OR REPLACE VIEW mart.dim_geography AS
SELECT c.country_code, c.name, c.region, c.hub_id, h.name AS hub_name, c.centroid_lat, c.centroid_lon
FROM org.country c LEFT JOIN org.hub h USING (hub_id);
CREATE OR REPLACE VIEW mart.dim_commodity AS SELECT * FROM org.commodity;
CREATE OR REPLACE VIEW mart.dim_partner AS
SELECT org_id AS partner_id, name, org_type AS partner_type, country_code FROM org.organisation WHERE org_type <> 'donor';
CREATE OR REPLACE VIEW mart.dim_donor AS
SELECT org_id AS donor_id, name, country_code FROM org.organisation WHERE org_type = 'donor';

-- Fact: annual grain from the live views (engine-materialised quarterly rows
-- are exposed through kpi.kpi_value; the API unions both by basis)
CREATE OR REPLACE VIEW mart.fact_kpi_result AS
SELECT d.kpi_id, d.level, d.program_id, d.project_id, d.year, d.year::text AS period_id,
       d.numerator, d.denominator, d.value, d.target,
       CASE WHEN d.target IS NULL OR d.target = 0 THEN NULL ELSE round(100.0 * d.value / d.target, 1) END AS achievement_pct,
       d.status AS performance_status,
       'live'::text AS basis
FROM ssv.kpi_dashboard d;

CREATE OR REPLACE VIEW mart.fact_kpi_value AS   -- engine output, both bases
SELECT v.kpi_id, v.level,
       CASE WHEN v.level = 'program' THEN v.entity_id END AS program_id,
       CASE WHEN v.level = 'project' THEN v.entity_id END AS project_id,
       v.period, v.value, v.numerator, v.denominator, v.basis, v.calc_run_id
FROM kpi.kpi_value v;

CREATE OR REPLACE VIEW mart.fact_finding AS
SELECT finding_id, source, "check", program_id, project_id, source_table, source_record_id,
       description, disposition, raised_at, decided_at
FROM kpi.finding;

-- -----------------------------------------------------------------------------
-- Staging monitor (deliverable 4): one row per source with its latest batch
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW stg.v_batch_status AS
WITH latest AS (
  SELECT DISTINCT ON (source_system) *
  FROM stg.load_batch ORDER BY source_system, started_at DESC
),
kobo_lag AS (
  SELECT batch_id, max(fetched_at - submitted_at) AS max_latency, count(*) AS rows_in_batch
  FROM kobo.submission WHERE batch_id IS NOT NULL GROUP BY batch_id
)
SELECT l.source_system, l.batch_id, l.arrival_path, l.status, l.started_at, l.finished_at,
       coalesce(l.row_count, k.rows_in_batch) AS row_count,
       k.max_latency,
       (SELECT count(*) FROM kobo.inbox i WHERE i.promoted_at IS NULL) AS inbox_pending,
       (SELECT bool_and(ok) FROM kobo.reconcile_status) AS kobo_reconciled
FROM latest l LEFT JOIN kobo_lag k USING (batch_id)
ORDER BY l.source_system;

-- =============================================================================
-- 0011_periods.sql — the quarterly grain
--
-- The contract's dashboards are annual *and* quarterly (checklist §"Quarterly
-- grain"). The live views of 0007–0009 are keyed on `year`, and a quarterly
-- figure cannot be derived from them: rule 3 forbids summing distinct counts,
-- and a count_distinct KPI's four quarters do not add up to its year whenever
-- an entity reported in two of them. A quarterly figure has to be recomputed
-- from the records at their own grain.
--
-- Rather than write a second copy of the 200-line feed view with a different
-- date expression — two definitions of one figure, free to drift — this
-- migration factors out the thing both grains need:
--
--   ssv.kpi_event          ONE row per source record that contributes to a
--                          record-grain KPI, carrying the date it happened,
--                          the entity key it is deduplicated by, and whether
--                          it is in the numerator. No period anywhere in it.
--   ssv.kpi_period_values  that spine aggregated over org.reporting_period, at
--                          whatever grain the period rows carry — today annual
--                          and quarterly, monthly the day someone seeds it.
--
-- The annual slice of ssv.kpi_period_values must equal ssv.kpi_dashboard row
-- for row, and `test_the_period_views_agree_with_the_annual_views` holds it
-- there. That test is what stops the spine drifting from the reference
-- implementation; the views stay the reference, and this is a second route to
-- the same number, checked against it rather than trusted.
--
-- WHAT HAS NO QUARTERLY FIGURE, and why — a figure nobody can compute must be
-- absent, not zero:
--   KPI 1, 2, 3     publication: pub.record carries a publication year and no
--                   finer date, so there is no quarter to put a paper in
--   KPI 9           weighted average of genetic gain: feed.genetic_gain is
--                   reported per year, not per trial date
--   KPI 10          latest validated compliance as of a date: a status, not an
--                   event. It has a value on every day, so "the quarter's
--                   figure" is a different question and takes a different
--                   query (DISTINCT ON over assessed_on)
--   KPI 13, 14      active collaborations: a span, not an event. Quarterly
--                   would mean "active at any point in the quarter", which
--                   needs a range overlap against the period and not a date
--   admin KPIs      org.admin_metrics carries `year`
-- =============================================================================

-- -----------------------------------------------------------------------------
-- The record spine. One UNION ALL arm per source family, at the finest grain
-- the family has. `entity` is the key the KPI deduplicates by (framework §6.2
-- and org.kpi.dedup_key); for the families that count events rather than
-- entities it is the source record itself, so count(DISTINCT entity) is the
-- count of records without a special case downstream. `in_numerator` is false
-- only on the percentage families' non-qualifying records.
--
-- `source` rides along so the door stays where it is: org.kpi.source decides
-- which family serves a KPI (rule 2), and the aggregate below joins on it, so
-- a KPI reachable through two families is still served by exactly one.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_event AS
-- survey door: registered respondents (KPI 6, 6a) and sustained users (12s).
-- The base view carries the submission's year; the date itself is one join away
-- on its primary key, and both come from kobo.submission.submitted_at.
WITH survey AS (
  SELECT b.program_id, b.project_id, s.submitted_at::date AS occurred_on,
         b.rsp_key, b.rsp_sex, b.registered, b.use_freq
  FROM ssv.kpi_survey_base b
  JOIN kobo.submission s USING (asset_uid, sub_id)
)
SELECT 'KPI 6'::text AS kpi_id, 'survey'::text AS source,
       program_id, project_id, occurred_on, rsp_key AS entity, true AS in_numerator
FROM survey WHERE registered
UNION ALL
SELECT 'KPI 6a', 'survey', program_id, project_id, occurred_on, rsp_key, rsp_sex = 'female'
FROM survey WHERE registered
UNION ALL
SELECT 'KPI 12s', 'survey', program_id, project_id, occurred_on, rsp_key, true
FROM survey WHERE use_freq >= 5
-- register door: students enrolled (4, 4a) and theses accepted (5, 5a)
UNION ALL
SELECT 'KPI 4', 'feed', program_id, project_id, enrolled_on, source_record_id, true
FROM feed.student
UNION ALL
SELECT 'KPI 4a', 'feed', program_id, project_id, enrolled_on, source_record_id, sex = 'female'
FROM feed.student
UNION ALL
SELECT 'KPI 5', 'feed', program_id, project_id, thesis_accepted_on, source_record_id, true
FROM feed.student WHERE thesis_accepted_on IS NOT NULL
UNION ALL
SELECT 'KPI 5a', 'feed', program_id, project_id, thesis_accepted_on, source_record_id, sex = 'female'
FROM feed.student WHERE thesis_accepted_on IS NOT NULL
-- national scientists trained (7, 7a), deduplicated by the attendee hash
UNION ALL
SELECT 'KPI 7', 'feed', program_id, project_id, course_date, attendee_hash, true
FROM feed.training_attendance WHERE attendee_role = 'national_scientist'
UNION ALL
SELECT 'KPI 7a', 'feed', program_id, project_id, course_date, attendee_hash, sex = 'female'
FROM feed.training_attendance WHERE attendee_role = 'national_scientist'
-- varieties released, deduplicated by variety_id across programmes
UNION ALL
SELECT 'KPI 8', 'feed', program_id, project_id, released_on, variety_id, true
FROM feed.variety_release
-- innovations catalogued and taken on
UNION ALL
SELECT 'KPI 11', 'feed', program_id, project_id, catalogued_on, innovation_id, true
FROM feed.taat_catalogue
UNION ALL
SELECT 'KPI 12', 'feed', program_id, project_id, adopted_on, innovation_id, true
FROM feed.innovation_adoption
-- engagements: awards (15), invitations (16), policy engagements (17). 15 and 16
-- count records; 17 counts events, several records of which can be one event.
UNION ALL
SELECT 'KPI 15', 'feed', program_id, project_id, occurred_on, source_record_id, true
FROM feed.engagement WHERE engagement_type = 'award'
UNION ALL
SELECT 'KPI 16', 'feed', program_id, project_id, occurred_on, source_record_id, true
FROM feed.engagement WHERE engagement_type = 'invitation'
UNION ALL
SELECT 'KPI 17', 'feed', program_id, project_id, occurred_on,
       coalesce(event_id, source_record_id), true
FROM feed.engagement WHERE engagement_type = 'policy_engagement'
-- approved proposals: the three inclusion percentages over one denominator
UNION ALL
SELECT k.kpi_id, 'feed', p.program_id, p.project_id,
       coalesce(p.decided_on, p.submitted_on), p.source_record_id,
       CASE k.kpi_id WHEN 'KPI 18' THEN p.has_gysi
                     WHEN 'KPI 19' THEN p.has_climate
                     ELSE p.has_nutrition END
FROM feed.proposal p CROSS JOIN (VALUES ('KPI 18'), ('KPI 19'), ('KPI 20')) k(kpi_id)
WHERE p.status = 'approved';

-- -----------------------------------------------------------------------------
-- The spine aggregated per reporting period, at all three levels.
--
-- Deduplication happens inside each (KPI, period, level) group, which is what
-- makes the quarters independent of one another and of the year: an entity
-- reported in Q1 and Q3 counts once in each quarter and once in the year, so
-- the quarters do NOT sum to the year and were never meant to. Rolling up from
-- entity keys rather than from the quarterly values is rule 3.
--
-- One aggregate serves three methods. A percentage divides its two counts; a
-- count or a sum is the numerator, and the count families whose `entity` is the
-- source record make count(DISTINCT entity) the record count.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_period_values AS
WITH dated AS (
  SELECT e.kpi_id, e.program_id, e.project_id, e.entity, e.in_numerator,
         p.period_id, p.period_type
  FROM ssv.kpi_event e
  JOIN org.kpi k ON k.kpi_id = e.kpi_id AND k.source = e.source
  JOIN org.reporting_period p
    ON e.occurred_on BETWEEN p.start_date AND p.end_date
   AND p.period_type IN ('annual', 'quarterly')
  WHERE e.occurred_on IS NOT NULL
),
agg AS (
  SELECT CASE WHEN GROUPING(project_id) = 0 THEN 'project'
              WHEN GROUPING(program_id) = 0 THEN 'program'
              ELSE 'institution' END AS level,
         kpi_id, period_id, period_type, program_id, project_id,
         count(DISTINCT entity) FILTER (WHERE in_numerator)::numeric AS n_numerator,
         count(DISTINCT entity)::numeric                             AS n_entities
  FROM dated
  GROUP BY GROUPING SETS ((kpi_id, period_id, period_type, program_id, project_id),
                          (kpi_id, period_id, period_type, program_id),
                          (kpi_id, period_id, period_type))
)
SELECT a.level, a.program_id, a.project_id, a.kpi_id,
       a.period_id, a.period_type, r.year, r.quarter,
       a.n_numerator AS numerator,
       CASE WHEN k.agg_rule = 'percentage' THEN a.n_entities END AS denominator,
       CASE WHEN k.agg_rule = 'percentage'
            THEN round(100.0 * a.n_numerator / nullif(a.n_entities, 0), 1)
            ELSE a.n_numerator END AS value
FROM agg a
JOIN org.kpi k USING (kpi_id)
JOIN org.reporting_period r ON r.period_id = a.period_id
WHERE NOT (a.level = 'project' AND a.project_id IS NULL)
  AND NOT (a.level = 'program' AND a.program_id IS NULL);

-- The quarterly half on its own, which is what the engine materialises and the
-- period picker offers. Annual stays where it has always been.
CREATE OR REPLACE VIEW ssv.kpi_quarterly AS
SELECT * FROM ssv.kpi_period_values WHERE period_type = 'quarterly';

COMMENT ON VIEW ssv.kpi_event IS
  'One row per source record contributing to a record-grain KPI, with its date and dedup entity. Period-free: ssv.kpi_period_values puts it in a period.';
COMMENT ON VIEW ssv.kpi_period_values IS
  'ssv.kpi_event aggregated per org.reporting_period at project/program/institution level. The annual slice equals ssv.kpi_dashboard for the KPIs it covers (tests/acceptance/test_d5_engine.py).';

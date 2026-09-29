-- =============================================================================
-- 0015_presentation.sql — what the dashboards need that the grains do not give
--
-- The screens of docs/mockups/ ask the warehouse three questions 0011 cannot
-- answer, and all three are the same question underneath: they are about a set
-- of entities rather than about a period's figure.
--
--   "1,999 people reached since 2020"   a distinct count over a WINDOW of
--                                       years, not over one period. It is not
--                                       the sum of the yearly figures and must
--                                       never be computed as one (rule 3).
--   "108 female of 188 · 57.6%"         the same figure SPLIT by an attribute
--                                       of the entity, recomputed from counts.
--   "not shown — only 23 respondents"   a figure WITHHELD because the group
--                                       behind it is too small to report.
--
-- Everything here is built on ssv.kpi_event, the period-free record spine of
-- 0011, for the same reason 0011 was written that way: a window figure and a
-- disaggregated figure both have to be recomputed from entity keys, and neither
-- can be derived from a table of periodic values. One spine, three readings of
-- it.
--
-- The third one is a policy, not a calculation, and it lives in the database on
-- purpose. A threshold enforced in a React component is a threshold the CSV
-- export does not have: the screen would suppress the figure and the file next
-- to it would hand it over. It is applied in SQL, once, and every reader of
-- these views inherits it.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Reporting policy. Not a calculation rule (those are org.kpi) and not access
-- control (that is auth.*) — the rules about what a figure may be shown as.
-- One row today; it is a table rather than a constant because the threshold is
-- the kind of number MELIA changes after a review and nobody should need a
-- deployment for.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.reporting_policy (
  policy_key text PRIMARY KEY,
  int_value  integer,
  note       text NOT NULL
);

INSERT INTO org.reporting_policy (policy_key, int_value, note) VALUES
  ('min_group_size', 30,
   'Smallest group of PEOPLE a disaggregated figure or a percentage may be reported for. Below it the count is shown and the derived figure is withheld: a share of a handful of people is both unstable and, with enough other columns beside it, identifying.')
ON CONFLICT (policy_key) DO NOTHING;

COMMENT ON TABLE org.reporting_policy IS
  'Presentation policy: how a computed figure may be shown. Calculation rules live in org.kpi, access in auth.*.';

CREATE OR REPLACE FUNCTION ssv.min_group_size() RETURNS integer
LANGUAGE sql STABLE AS $$
  SELECT coalesce((SELECT int_value FROM org.reporting_policy WHERE policy_key = 'min_group_size'), 0);
$$;

-- Who the threshold protects.
--
-- A disclosure threshold is about people, and applying it to everything with a
-- denominator is the mistake that makes one useless. "% of approved proposals
-- with a GYSI component" runs on ten to thirty proposals a year — a real and
-- perfectly publishable figure that a blanket n<30 rule would blank out
-- institution-wide, along with KPI 19 and KPI 20, teaching every reader to
-- ignore the suppression notice. It is the entity behind the figure that
-- decides, so the catalogue records it: one catalogue, one place (rule 1).
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS counts_people boolean NOT NULL DEFAULT false;

COMMENT ON COLUMN org.kpi.counts_people IS
  'The thing this KPI counts is a person. Drives the small-group reporting threshold (ssv.min_group_size): a share of few people can identify them, a share of few proposals cannot.';

UPDATE org.kpi SET counts_people = true
WHERE kpi_id IN ('KPI 4', 'KPI 4a',    -- students enrolled, and their sex split
                 'KPI 5', 'KPI 5a',    -- theses accepted: one per student
                 'KPI 6', 'KPI 6a',    -- respondents registered
                 'KPI 7', 'KPI 7a',    -- national scientists trained
                 'KPI 12s');           -- sustained users

-- -----------------------------------------------------------------------------
-- Cumulative distinct counts over a window of years.
--
-- A function rather than a view because the window is the caller's question:
-- "since 2020, through 2024" is one of about thirty useful windows and
-- materialising the cross product would mean deduplicating every entity set
-- thirty times to serve one card.
--
-- The shape of the aggregate is deliberately identical to ssv.kpi_period_values
-- — same GROUPING SETS, same numerator/denominator treatment, same join to
-- org.kpi on (kpi_id, source) so the door stays where rule 2 put it. Only the
-- date predicate differs. Called with a single year it must return that year's
-- annual figure exactly, which is what test_a_one_year_window_is_the_annual
-- _figure holds it to.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION ssv.kpi_cumulative(p_since_year integer, p_through_year integer)
RETURNS TABLE (
  level        text,
  program_id   text,
  project_id   text,
  kpi_id       text,
  since_year   integer,
  through_year integer,
  numerator    numeric,
  denominator  numeric,
  value        numeric
)
LANGUAGE sql STABLE AS $$
  WITH windowed AS (
    SELECT e.kpi_id, e.program_id, e.project_id, e.entity, e.in_numerator
    FROM ssv.kpi_event e
    JOIN org.kpi k ON k.kpi_id = e.kpi_id AND k.source = e.source
    WHERE e.occurred_on IS NOT NULL
      AND e.occurred_on >= make_date(p_since_year, 1, 1)
      AND e.occurred_on <= make_date(p_through_year, 12, 31)
  ),
  agg AS (
    SELECT CASE WHEN GROUPING(w.project_id) = 0 THEN 'project'
                WHEN GROUPING(w.program_id) = 0 THEN 'program'
                ELSE 'institution' END AS level,
           w.kpi_id, w.program_id, w.project_id,
           count(DISTINCT w.entity) FILTER (WHERE w.in_numerator)::numeric AS n_numerator,
           count(DISTINCT w.entity)::numeric                               AS n_entities
    FROM windowed w
    GROUP BY GROUPING SETS ((w.kpi_id, w.program_id, w.project_id),
                            (w.kpi_id, w.program_id),
                            (w.kpi_id))
  )
  SELECT a.level, a.program_id, a.project_id, a.kpi_id,
         p_since_year, p_through_year,
         a.n_numerator,
         CASE WHEN k.agg_rule = 'percentage' THEN a.n_entities END,
         CASE WHEN k.agg_rule = 'percentage'
              THEN round(100.0 * a.n_numerator / nullif(a.n_entities, 0), 1)
              ELSE a.n_numerator END
  FROM agg a
  JOIN org.kpi k ON k.kpi_id = a.kpi_id
  WHERE NOT (a.level = 'project' AND a.project_id IS NULL)
    AND NOT (a.level = 'program' AND a.program_id IS NULL);
$$;

COMMENT ON FUNCTION ssv.kpi_cumulative(integer, integer) IS
  'Distinct entities contributing to a KPI across a window of years, at project/program/institution level. Not the sum of the yearly figures: an entity active in three years is counted once here and three times there.';

-- -----------------------------------------------------------------------------
-- The record spine, carrying the entity attributes a figure can be split by.
--
-- Separate from ssv.kpi_event rather than columns added to it, because the
-- attribute belongs to the entity and only three of the source families have
-- one. Adding a mostly-NULL `sex` to the spine would invite a reader to
-- disaggregate a KPI that has no such attribute and get a single "not recorded"
-- bar back, which reads as missing data rather than as a question that does not
-- apply.
--
-- 'not recorded' is a value, never a dropped row. The parts of a split must
-- cover the whole: a breakdown whose bars quietly stop short of the total is a
-- breakdown that lies about the total.
--
-- ONE VALUE PER ENTITY, and this is the subtle part. The attribute is recorded
-- on the record, not on the person, and a person appears in many records: 25
-- respondents in the demo data are recorded female in one submission and male
-- in another. Splitting by the record's value would put them in two cells of a
-- two-cell split, and the parts would come to more than the whole — which is
-- how this was found, by the test below refusing to let a breakdown overrun its
-- own total.
--
-- So the entity's value is resolved once, from its most recent record, and that
-- value is used wherever the entity appears. Resolving globally rather than per
-- group is what makes the split partition at project, program AND institution
-- level at the same time; resolved per group, one person could be female in a
-- project and male in the programme above it.
--
-- The conflict itself is not repaired and not dropped — `respondent_sex_conflict`
-- in me_platform/quality/run.py raises a kpi.finding per affected person, which
-- is where a contradiction in the source belongs (rule 4). Until someone
-- dispositions it, the number of people whose split disagrees with KPI 6a is
-- exactly the number of findings.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_event_dim AS
WITH survey AS (
  SELECT b.program_id, b.project_id, s.submitted_at::date AS occurred_on,
         b.rsp_key, b.rsp_sex, b.registered, b.use_freq
  FROM ssv.kpi_survey_base b
  JOIN kobo.submission s USING (asset_uid, sub_id)
),
respondent_sex AS (
  SELECT DISTINCT ON (rsp_key) rsp_key, rsp_sex
  FROM survey WHERE rsp_sex IS NOT NULL
  ORDER BY rsp_key, occurred_on DESC, rsp_sex
),
attendee_sex AS (
  SELECT DISTINCT ON (attendee_hash) attendee_hash, sex
  FROM feed.training_attendance
  WHERE attendee_role = 'national_scientist' AND sex IS NOT NULL
  ORDER BY attendee_hash, course_date DESC, sex
)
SELECT 'KPI 6'::text AS kpi_id, 'survey'::text AS source, s.program_id, s.project_id, s.occurred_on,
       s.rsp_key AS entity, true AS in_numerator,
       'sex'::text AS dimension, coalesce(r.rsp_sex, 'not recorded') AS dim_value
FROM survey s LEFT JOIN respondent_sex r USING (rsp_key)
WHERE s.registered
UNION ALL
SELECT 'KPI 12s', 'survey', s.program_id, s.project_id, s.occurred_on,
       s.rsp_key, true, 'sex', coalesce(r.rsp_sex, 'not recorded')
FROM survey s LEFT JOIN respondent_sex r USING (rsp_key)
WHERE s.use_freq >= 5
UNION ALL
SELECT 'KPI 4', 'feed', program_id, project_id, enrolled_on,
       source_record_id, true, 'sex', coalesce(sex, 'not recorded')
FROM feed.student
UNION ALL
SELECT 'KPI 5', 'feed', program_id, project_id, thesis_accepted_on,
       source_record_id, true, 'sex', coalesce(sex, 'not recorded')
FROM feed.student WHERE thesis_accepted_on IS NOT NULL
UNION ALL
SELECT 'KPI 7', 'feed', t.program_id, t.project_id, t.course_date,
       t.attendee_hash, true, 'sex', coalesce(a.sex, 'not recorded')
FROM feed.training_attendance t LEFT JOIN attendee_sex a USING (attendee_hash)
WHERE t.attendee_role = 'national_scientist';

COMMENT ON VIEW ssv.kpi_event_dim IS
  'ssv.kpi_event restricted to the count KPIs whose entity carries an attribute worth splitting by, with that attribute resolved to one value per entity from its most recent record. The percentage KPIs are absent on purpose: 6a IS the split of 6.';

-- -----------------------------------------------------------------------------
-- A figure split by an entity attribute, per reporting period and level.
--
-- `group_size` is the whole the parts belong to, and it is what the threshold
-- is tested against — not the individual cell. Suppressing only the small cells
-- would leave the rest of the row, and the total, to give the small one away by
-- subtraction; suppressing the row keeps the group size visible, which is the
-- honest thing to show and the thing the reader needs in order to know why.
--
-- The threshold only binds where org.kpi.counts_people is true; a split of
-- something that is not a person has nobody to identify.
--
-- `share` is recomputed from the two counts every time. It is never an average
-- of project shares and never a share of a deduplicated parent total — the
-- parts of THIS group over THIS group (rule 3).
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_disaggregation AS
WITH dated AS (
  SELECT d.kpi_id, d.program_id, d.project_id, d.entity, d.dimension, d.dim_value,
         p.period_id, p.period_type
  FROM ssv.kpi_event_dim d
  JOIN org.kpi k ON k.kpi_id = d.kpi_id AND k.source = d.source
  JOIN org.reporting_period p
    ON d.occurred_on BETWEEN p.start_date AND p.end_date
   AND p.period_type IN ('annual', 'quarterly')
  WHERE d.occurred_on IS NOT NULL AND d.in_numerator
),
agg AS (
  SELECT CASE WHEN GROUPING(project_id) = 0 THEN 'project'
              WHEN GROUPING(program_id) = 0 THEN 'program'
              ELSE 'institution' END AS level,
         kpi_id, period_id, period_type, program_id, project_id, dimension, dim_value,
         count(DISTINCT entity)::numeric AS n_entities
  FROM dated
  GROUP BY GROUPING SETS (
    (kpi_id, period_id, period_type, dimension, dim_value, program_id, project_id),
    (kpi_id, period_id, period_type, dimension, dim_value, program_id),
    (kpi_id, period_id, period_type, dimension, dim_value))
),
-- The group the parts are parts of, deduplicated in its own right: an entity
-- reported by two projects of one program is one person in the program's group
-- and one person in exactly one of its sex cells.
whole AS (
  SELECT CASE WHEN GROUPING(project_id) = 0 THEN 'project'
              WHEN GROUPING(program_id) = 0 THEN 'program'
              ELSE 'institution' END AS level,
         kpi_id, period_id, period_type, program_id, project_id, dimension,
         count(DISTINCT entity)::numeric AS group_size
  FROM dated
  GROUP BY GROUPING SETS (
    (kpi_id, period_id, period_type, dimension, program_id, project_id),
    (kpi_id, period_id, period_type, dimension, program_id),
    (kpi_id, period_id, period_type, dimension))
)
SELECT a.level, a.program_id, a.project_id, a.kpi_id,
       a.period_id, a.period_type, r.year, r.quarter,
       a.dimension, a.dim_value,
       w.group_size,
       (k.counts_people AND w.group_size < ssv.min_group_size()) AS suppressed,
       CASE WHEN NOT k.counts_people OR w.group_size >= ssv.min_group_size()
            THEN a.n_entities END AS numerator,
       CASE WHEN NOT k.counts_people OR w.group_size >= ssv.min_group_size()
            THEN round(100.0 * a.n_entities / nullif(w.group_size, 0), 1) END AS share
FROM agg a
JOIN org.kpi k ON k.kpi_id = a.kpi_id
JOIN whole w
  ON  w.level = a.level AND w.kpi_id = a.kpi_id AND w.period_id = a.period_id
  AND w.dimension = a.dimension
  AND w.program_id IS NOT DISTINCT FROM a.program_id
  AND w.project_id IS NOT DISTINCT FROM a.project_id
JOIN org.reporting_period r ON r.period_id = a.period_id
WHERE NOT (a.level = 'project' AND a.project_id IS NULL)
  AND NOT (a.level = 'program' AND a.program_id IS NULL);

COMMENT ON VIEW ssv.kpi_disaggregation IS
  'A count KPI split by an entity attribute, per period and level, with the group it is a share of. Shares are recomputed from counts; rows whose group is below ssv.min_group_size() withhold numerator and share and show only the group size.';

-- -----------------------------------------------------------------------------
-- The same threshold over the ordinary percentage figures.
--
-- ssv.kpi_period_values already carries a percentage KPI's denominator, which
-- IS its group size, so this view adds no arithmetic — only the policy, so that
-- the Compare screen and its export read the withholding from the same place
-- the disaggregation does. A count KPI has no group behind its figure to be
-- small, and is never suppressed.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_period_reported AS
SELECT v.*,
       v.denominator AS group_size,
       (k.counts_people AND v.denominator IS NOT NULL
        AND v.denominator < ssv.min_group_size()) AS suppressed,
       CASE WHEN NOT k.counts_people OR v.denominator IS NULL
                 OR v.denominator >= ssv.min_group_size()
            THEN v.value END AS reported_value
FROM ssv.kpi_period_values v
JOIN org.kpi k ON k.kpi_id = v.kpi_id;

COMMENT ON VIEW ssv.kpi_period_reported IS
  'ssv.kpi_period_values with the small-group policy applied: reported_value is NULL where a counts_people KPI''s denominator is below ssv.min_group_size(). value stays, for the readers entitled to it.';

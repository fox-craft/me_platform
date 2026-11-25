-- =============================================================================
-- Survey Standardization Project — KPI Dashboard extension
-- org_schema.sql : organizational hierarchy + KPI computation layer
--
-- Apply AFTER schema.sql. Idempotent (IF NOT EXISTS / OR REPLACE / upserts).
--
-- Adds:
--   * org.program / org.project        — the Institution > Program > Project
--                                        hierarchy (institution = the rollup)
--   * kobo.asset.project_id            — links every form (and therefore every
--                                        submission) into the hierarchy
--   * org.kpi                          — KPI registry: category, unit, source,
--                                        aggregation rule (Framework §11)
--   * org.kpi_target                   — optional targets per level/year
--   * org.admin_metrics                — administrative KPI records (mock in
--                                        the demo; real registries later)
--   * ssv.kpi_survey_values            — survey-derived KPIs computed at
--                                        project/program/institution grain
--                                        FROM RESPONDENT-LEVEL ROWS (never by
--                                        summing lower-level KPI values):
--                                        distinct counts deduplicate across
--                                        projects natively; percentages are
--                                        recomputed per level (Framework §6.2)
--   * ssv.kpi_admin_values             — admin KPIs rolled up by rule
--   * ssv.kpi_dashboard                — the unified query surface
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS org;

-- -----------------------------------------------------------------------------
-- Hierarchy
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.program (
  program_id  text PRIMARY KEY,           -- e.g. 'DEX'
  name        text NOT NULL,
  description text
);

CREATE TABLE IF NOT EXISTS org.project (
  project_id  text PRIMARY KEY,           -- e.g. 'DEX-01'
  program_id  text NOT NULL REFERENCES org.program(program_id),
  name        text NOT NULL,
  start_year  int  NOT NULL,
  end_year    int  NOT NULL,
  description text,
  CHECK (end_year >= start_year)
);

-- Link forms into the hierarchy. NULL = not project-scoped (e.g. PoC test
-- assets); such submissions are excluded from KPI views by the inner join.
ALTER TABLE kobo.asset ADD COLUMN IF NOT EXISTS
  project_id text REFERENCES org.project(project_id);

-- -----------------------------------------------------------------------------
-- KPI registry (Framework: 20 KPIs, 5 categories; aggregation typology §11)
-- agg_rule: how values roll up across projects/programs —
--   count_distinct : COUNT(DISTINCT entity) recomputed from row level
--   sum            : plain additive count
--   percentage     : numerator/denominator recomputed at every level, x 100
--   ratio          : numerator/denominator recomputed at every level, not x 100
--                    (e.g. papers per staff member)
--   latest_status  : most recent validated observation, never summed
--   average        : weighted average from row level
-- source: survey | admin  (which value view serves it)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.kpi (
  kpi_id     text PRIMARY KEY,
  kpi_name   text NOT NULL,
  category   text NOT NULL,
  unit       text NOT NULL,
  agg_rule   text NOT NULL CHECK (agg_rule IN
               ('count_distinct','sum','percentage','ratio','latest_status','average')),
  source     text NOT NULL CHECK (source IN ('survey','admin')),
  definition text,                         -- demo operationalization, stated plainly
  sort_order int                           -- presentation order: kpi_id is text, so
                                           -- lexicographic sort scrambles ('KPI 10'
                                           -- before 'KPI 2'); gapped integers keep
                                           -- sub-indicators after their parent and
                                           -- leave room for insertions
);
-- migration for databases created before sort_order existed
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS sort_order int;
-- migration for databases created before the 'ratio' rule existed
ALTER TABLE org.kpi DROP CONSTRAINT IF EXISTS kpi_agg_rule_check;
ALTER TABLE org.kpi ADD CONSTRAINT kpi_agg_rule_check CHECK (agg_rule IN
  ('count_distinct','sum','percentage','ratio','latest_status','average'));

INSERT INTO org.kpi VALUES
  ('KPI 1',  'Papers in Thomson-indexed journals',            'Research Outputs',                'papers',   'sum',            'admin',  'Mock registry records', 10),
  ('KPI 2',  'Papers per Internationally Recruited Staff',    'Research Outputs',                'ratio',    'ratio',          'admin',  'papers / IRS headcount, recomputed at every level', 20),
  ('KPI 3',  'Papers with impact factor > 10',                'Research Outputs',                'papers',   'sum',            'admin',  'Mock registry records', 30),
  ('KPI 4',  'PhD and MSc students enrolled',                 'Training and Capacity Building',  'students', 'sum',            'admin',  'Mock registry records', 40),
  ('KPI 4a', '% enrolled students who are female',            'Training and Capacity Building',  '%',        'percentage',     'admin',  'female / total enrolled', 45),
  ('KPI 5',  'PhD and MSc theses accepted',                   'Training and Capacity Building',  'theses',   'sum',            'admin',  'Mock registry records', 50),
  ('KPI 5a', '% theses by female students',                   'Training and Capacity Building',  '%',        'percentage',     'admin',  'female / total theses', 55),
  ('KPI 6',  'Delivery partners trained',                     'Training and Capacity Building',  'people',   'count_distinct', 'survey', 'PROVISIONAL (not yet aligned with the Design & Implementation Framework): distinct respondents with exp_registered = yes or a named project training attended (exp_training_named); dedup on rsp_key', 60),
  ('KPI 6a', '% delivery partners trained who are female',    'Training and Capacity Building',  '%',        'percentage',     'survey', 'female distinct / total distinct (KPI 6)', 65),
  ('KPI 7',  'National scientists trained',                   'Training and Capacity Building',  'people',   'count_distinct', 'admin',  'Mock training-register records', 70),
  ('KPI 7a', '% scientists trained who are female',           'Training and Capacity Building',  '%',        'percentage',     'admin',  'female / total trained', 75),
  ('KPI 8',  'Varieties released',                            'Product Development',             'varieties','sum',            'admin',  'Mock release-registry records', 80),
  ('KPI 9',  'Average % yield-related genetic gain',          'Product Development',             '%',        'average',        'admin',  'Mock trial estimates', 90),
  ('KPI 10', 'Crop Trust performance compliance rate',        'Product Development',             '%',        'latest_status',  'admin',  'Latest validated status, never summed', 100),
  ('KPI 11', 'Innovations in TAAT e-Catalogue',               'Product Development',             'items',    'sum',            'admin',  'Mock catalogue records', 110),
  ('KPI 12', 'Innovations taken on by scaling partners',      'Product Development',             'people',   'count_distinct', 'survey', 'PROVISIONAL (not yet aligned with the Design & Implementation Framework): distinct respondents with use_ever_own = yes; dedup on rsp_key', 120),
  ('KPI 13', 'Collaborations with ARIs',                      'Recognition and Reputation',      'partners', 'sum',            'admin',  'Mock partnership registry', 130),
  ('KPI 14', 'Active collaborations with scaling partners',   'Recognition and Reputation',      'partners', 'sum',            'admin',  'Mock partnership registry', 140),
  ('KPI 15', 'Awards to staff or project teams',              'Recognition and Reputation',      'awards',   'sum',            'admin',  'Mock records', 150),
  ('KPI 16', 'Invitations for presentations or seminars',     'Recognition and Reputation',      'invites',  'sum',            'admin',  'Mock records', 160),
  ('KPI 17', 'Direct engagements with senior policy makers',  'Recognition and Reputation',      'meetings', 'sum',            'admin',  'Mock records', 170),
  ('KPI 18', '% proposals with gender/youth/inclusion',       'Society Impact and Inclusion',    '%',        'percentage',     'admin',  'flagged / total approved proposals', 180),
  ('KPI 19', '% proposals with adaptation/mitigation',        'Society Impact and Inclusion',    '%',        'percentage',     'admin',  'flagged / total approved proposals', 190),
  ('KPI 20', '% proposals with nutrition and health',         'Society Impact and Inclusion',    '%',        'percentage',     'admin',  'flagged / total approved proposals', 200)
ON CONFLICT (kpi_id) DO UPDATE SET
  kpi_name = EXCLUDED.kpi_name, category = EXCLUDED.category,
  unit = EXCLUDED.unit, agg_rule = EXCLUDED.agg_rule,
  source = EXCLUDED.source, definition = EXCLUDED.definition,
  sort_order = EXCLUDED.sort_order;

-- -----------------------------------------------------------------------------
-- Targets (optional; enables target-vs-actual / traffic lights)
-- level: 'project' | 'program' | 'institution'; entity_id NULL at institution
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.kpi_target (
  kpi_id    text NOT NULL REFERENCES org.kpi(kpi_id),
  level     text NOT NULL CHECK (level IN ('project','program','institution')),
  entity_id text NOT NULL DEFAULT '*',    -- project_id / program_id / '*'
  year      int  NOT NULL,
  target    numeric NOT NULL,
  PRIMARY KEY (kpi_id, level, entity_id, year)
);

-- -----------------------------------------------------------------------------
-- Administrative KPI records. One row per KPI x owning entity x year.
-- Counts carry numerator only; percentage KPIs carry numerator AND denominator
-- so every level recomputes the share instead of averaging shares.
-- project_id NULL = the record is owned at program level (most admin KPIs).
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.admin_metrics (
  kpi_id      text NOT NULL REFERENCES org.kpi(kpi_id),
  program_id  text NOT NULL REFERENCES org.program(program_id),
  project_id  text REFERENCES org.project(project_id),
  year        int  NOT NULL,
  numerator   numeric NOT NULL,
  denominator numeric,                    -- NULL for plain counts
  note        text
);
CREATE UNIQUE INDEX IF NOT EXISTS admin_metrics_uniq
  ON org.admin_metrics (kpi_id, program_id, year, coalesce(project_id, ''));

-- -----------------------------------------------------------------------------
-- Survey-derived KPI values at all three levels.
-- Computed from respondent-level rows with GROUPING SETS, so:
--   * COUNT(DISTINCT rsp_key) at program grain deduplicates people who appear
--     in several projects of the same program (never sum of project counts);
--   * percentages are recomputed from numerator/denominator at every level.
-- Consent-refused interviews are excluded; consent-waived (NULL) forms count.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.kpi_survey_base AS
SELECT p.program_id,
       p.project_id,
       extract(year FROM s.interviewed_at)::int       AS year,   -- interview, not upload
       s.rsp_key,
       s.rsp_sex,
       -- "trained/registered": exp_registered = yes (test forms) OR any named
       -- project training attended (library-block forms: exp_training_named ≠ none)
       (coalesce(ssv.yn(s.data, 'exp/exp_registered'), false)
        OR coalesce(array_length(array_remove(ssv.multi(s.data, 'exp/exp_training_named'), 'none'), 1) > 0,
                    false))                                AS registered,
       ssv.yn(s.data, 'use/use_ever_own')             AS adopter,
       coalesce(ssv.num(s.data, 'use/use_freq'),
                ssv.num(s.data, 'use/use_frequency')) AS use_freq
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid)
JOIN org.project p ON p.project_id = a.project_id
WHERE s.consent IS DISTINCT FROM false
  AND s.rsp_key IS NOT NULL;

CREATE OR REPLACE VIEW ssv.kpi_survey_values AS
WITH agg AS (
  SELECT
    CASE WHEN GROUPING(project_id) = 0 THEN 'project'
         WHEN GROUPING(program_id) = 0 THEN 'program'
         ELSE 'institution' END                                     AS level,
    program_id, project_id, year,
    count(DISTINCT rsp_key) FILTER (WHERE registered)               AS n_registered,
    count(DISTINCT rsp_key) FILTER (WHERE registered
                                      AND rsp_sex = 'female')       AS n_registered_f,
    count(DISTINCT rsp_key) FILTER (WHERE adopter)                  AS n_adopters
  FROM ssv.kpi_survey_base
  GROUP BY GROUPING SETS ((program_id, project_id, year),
                          (program_id, year),
                          (year))
)
SELECT level, program_id, project_id, year, k.kpi_id, v.numerator, v.denominator,
       CASE WHEN v.denominator IS NULL THEN v.numerator
            ELSE round(100.0 * v.numerator / nullif(v.denominator, 0), 1)
       END AS value
FROM agg,
LATERAL (VALUES
  ('KPI 6',   n_registered::numeric,   NULL::numeric),
  ('KPI 6a',  n_registered_f::numeric, n_registered::numeric),
  ('KPI 12',  n_adopters::numeric,     NULL::numeric)
) AS v(kpi_id, numerator, denominator)
JOIN org.kpi k ON k.kpi_id = v.kpi_id;

-- -----------------------------------------------------------------------------
-- Admin KPI values at all three levels, rolled up by agg_rule.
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
    max(m.numerator)   AS latest_numerator            -- one record/entity/year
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
         WHEN 'ratio'         THEN round(numerator / nullif(denominator, 0), 2)
         WHEN 'average'       THEN round(avg_numerator, 2)
         WHEN 'latest_status' THEN latest_numerator
         ELSE numerator
       END AS value
FROM agg
WHERE NOT (level = 'project' AND project_id IS NULL);  -- program-owned records
                                                       -- have no project grain

-- -----------------------------------------------------------------------------
-- The unified dashboard surface.
-- -----------------------------------------------------------------------------
-- DROP first: CREATE OR REPLACE cannot add/reorder view columns (sort_order
-- was added to the head of the column list in a later revision)
DROP VIEW IF EXISTS ssv.kpi_dashboard;
CREATE VIEW ssv.kpi_dashboard AS
SELECT k.sort_order, k.category, v.kpi_id, k.kpi_name, k.unit, k.source, k.agg_rule,
       v.level,
       coalesce(pr.name, v.program_id)  AS program,
       coalesce(pj.name, v.project_id)  AS project,
       v.program_id, v.project_id, v.year,
       v.numerator, v.denominator, v.value,
       t.target,
       CASE WHEN t.target IS NULL THEN NULL
            WHEN v.value >= t.target THEN 'on_track'
            WHEN v.value >= 0.8 * t.target THEN 'at_risk'
            ELSE 'off_track' END AS status
FROM (SELECT * FROM ssv.kpi_survey_values
      UNION ALL
      SELECT * FROM ssv.kpi_admin_values) v
JOIN org.kpi k USING (kpi_id)
LEFT JOIN org.program pr ON pr.program_id = v.program_id
LEFT JOIN org.project pj ON pj.project_id = v.project_id
LEFT JOIN org.kpi_target t
       ON t.kpi_id = v.kpi_id AND t.year = v.year AND t.level = v.level
      AND t.entity_id = coalesce(v.project_id, v.program_id, '*');

-- migration: KPI 12s ("sustained users") was a demo sub-indicator, not in the
-- Design & Implementation Framework; remove it from databases that have it
DELETE FROM org.kpi_target WHERE kpi_id = 'KPI 12s';
DELETE FROM org.admin_metrics WHERE kpi_id = 'KPI 12s';
DELETE FROM org.kpi WHERE kpi_id = 'KPI 12s';

-- =============================================================================
-- 0005_kpi.sql — the KPI catalogue and the M&E engine store (deliverable 5)
--
-- Catalogue: org.kpi from ssv-warehouse/org_schema.sql is kept as THE
-- catalogue (the survey and publication views already join to it) and
-- widened for the six aggregation methods and the three source doors.
-- kpi.definition is a view over it with the warehouse-design column names.
--
-- Engine store (new, per kpi-warehouse-design §5.3): versioned mapping,
-- calculation runs, project contributions with per-record drill-down,
-- program/institution results, period snapshots, alerts.
--
-- Workflow tables from access-control-poc (admin_record, finding,
-- period_approval, kpi_value) are kept under kpi.* so the access-control test
-- matrices keep running; kpi_value(basis) is what the engine publishes.
-- Idempotent.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS kpi;

-- -----------------------------------------------------------------------------
-- Catalogue (base: org_schema.sql; agg_rule widened, source widened)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.kpi (
  kpi_id     text PRIMARY KEY,
  kpi_name   text NOT NULL,
  category   text NOT NULL,
  unit       text NOT NULL,
  agg_rule   text NOT NULL,
  source     text NOT NULL,
  definition text,
  sort_order int
);
ALTER TABLE org.kpi DROP CONSTRAINT IF EXISTS kpi_agg_rule_check;
ALTER TABLE org.kpi ADD CONSTRAINT kpi_agg_rule_check CHECK (agg_rule IN
  ('count_distinct','sum','percentage','latest_status','average','weighted_average','cumulative','ratio'));
ALTER TABLE org.kpi DROP CONSTRAINT IF EXISTS kpi_source_check;
ALTER TABLE org.kpi ADD CONSTRAINT kpi_source_check CHECK (source IN ('survey','publication','feed','admin'));
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS parent_kpi_id    text REFERENCES org.kpi(kpi_id);
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS category_code    text;        -- research_outputs | training_and_capacity_building | …
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS unit_type        text;        -- count | percentage | indexed_value | rate
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS result_type      text;        -- which record family feeds it (see kpi.contribution_record.result_type)
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS dedup_key        text;        -- documented entity key for count_distinct
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS filter_expr      text;        -- SQL predicate applied to the record family
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS numerator_expr   text;
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS denominator_expr text;
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS weight_expr      text;
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS evidence_type    text;        -- publication_doi | thesis_record | gazette_notice | document | kobo_submission | other
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS owner_program_id text REFERENCES org.program(program_id);
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS reporting_frequency text NOT NULL DEFAULT 'quarterly';
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS effective_from   date;
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS effective_to     date;
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS data_source      text;
ALTER TABLE org.kpi ADD COLUMN IF NOT EXISTS calculation_rule text;

-- The 24 indicators (seed/reference/kpi_definitions.csv is the editable
-- source; this insert makes a fresh database usable without the seed step).
INSERT INTO org.kpi (kpi_id, kpi_name, category, unit, agg_rule, source, definition, sort_order) VALUES
  ('KPI 1',  'Papers in Thomson-indexed journals',            'Research Outputs',                'papers',   'sum',            'publication', 'COUNT(DISTINCT paper) from pub.record: Article/Review in SCIE/SSCI/AHCI/ESCI with a matched IITA author; distinct at each level', 10),
  ('KPI 2',  'Papers per Internationally Recruited Staff',    'Research Outputs',                'ratio',    'ratio',          'publication', 'KPI 1 numerator / IRS FTE-years from org.staff_assignment, recomputed at each level', 20),
  ('KPI 3',  'Papers with impact factor > 10',                'Research Outputs',                'papers',   'sum',            'publication', 'KPI 1 papers whose journal has JIF > 10 in the publication year (pub.journal_metric)', 30),
  ('KPI 4',  'PhD and MSc students enrolled',                 'Training and Capacity Building',  'students', 'count_distinct', 'feed',  'COUNT(DISTINCT student) from feed.student enrolled in period', 40),
  ('KPI 4a', '% enrolled students who are female',            'Training and Capacity Building',  '%',        'percentage',     'feed',  'female / total enrolled (KPI 4)', 45),
  ('KPI 5',  'PhD and MSc theses accepted',                   'Training and Capacity Building',  'theses',   'count_distinct', 'feed',  'COUNT(DISTINCT student) with thesis_accepted_on in period', 50),
  ('KPI 5a', '% theses by female students',                   'Training and Capacity Building',  '%',        'percentage',     'feed',  'female / total theses (KPI 5)', 55),
  ('KPI 6',  'Delivery partners trained',                     'Training and Capacity Building',  'people',   'count_distinct', 'survey','Distinct respondents with exp_registered = yes or a named project training attended; dedup on rsp_key', 60),
  ('KPI 6a', '% delivery partners trained who are female',    'Training and Capacity Building',  '%',        'percentage',     'survey','female distinct / total distinct (KPI 6)', 65),
  ('KPI 7',  'National scientists trained',                   'Training and Capacity Building',  'people',   'count_distinct', 'feed',  'Distinct course attendees from feed.training_attendance (switch source to survey when the Kobo course-attendance form is live); dedup on attendee hash', 70),
  ('KPI 7a', '% scientists trained who are female',           'Training and Capacity Building',  '%',        'percentage',     'feed',  'female / total trained (KPI 7)', 75),
  ('KPI 8',  'Varieties released',                            'Product Development',             'varieties','sum',            'feed',  'feed.variety_release, deduplicated by variety_id across programs', 80),
  ('KPI 9',  'Average % yield-related genetic gain',          'Product Development',             '%',        'weighted_average','feed', 'Σ(trial_count × gain_pct) / Σ trial_count across crops (feed.genetic_gain)', 90),
  ('KPI 10', 'Crop Trust performance compliance rate',        'Product Development',             '%',        'latest_status',  'feed',  'Most recent validated feed.genebank_assessment on or before period end; never summed', 100),
  ('KPI 11', 'Innovations in TAAT e-Catalogue',               'Product Development',             'items',    'count_distinct', 'feed',  'COUNT(DISTINCT innovation_id) from feed.taat_catalogue', 110),
  ('KPI 12', 'Innovations taken on by scaling partners',      'Product Development',             'items',    'count_distinct', 'feed',  'COUNT(DISTINCT innovation_id) from feed.innovation_adoption', 120),
  ('KPI 13', 'Collaborations with ARIs',                      'Recognition and Reputation',      'partners', 'count_distinct', 'feed',  'COUNT(DISTINCT partner_org_id) from feed.collaboration where partner_type = ari, active in period', 130),
  ('KPI 14', 'Active collaborations with scaling partners',   'Recognition and Reputation',      'partners', 'count_distinct', 'feed',  'COUNT(DISTINCT source_record_id) from feed.collaboration where partner_type = scaling_partner, active in period', 140),
  ('KPI 15', 'Awards to staff or project teams',              'Recognition and Reputation',      'awards',   'sum',            'feed',  'feed.engagement where engagement_type = award', 150),
  ('KPI 16', 'Invitations for presentations or seminars',     'Recognition and Reputation',      'invites',  'sum',            'feed',  'feed.engagement where engagement_type = invitation', 160),
  ('KPI 17', 'Direct engagements with senior policy makers',  'Recognition and Reputation',      'meetings', 'sum',            'feed',  'feed.engagement where engagement_type = policy_engagement, deduplicated by event_id', 170),
  ('KPI 18', '% proposals with gender/youth/inclusion',       'Society Impact and Inclusion',    '%',        'percentage',     'feed',  'has_gysi / approved proposals decided in period (feed.proposal)', 180),
  ('KPI 19', '% proposals with adaptation/mitigation',        'Society Impact and Inclusion',    '%',        'percentage',     'feed',  'has_climate / approved proposals decided in period', 190),
  ('KPI 20', '% proposals with nutrition and health',         'Society Impact and Inclusion',    '%',        'percentage',     'feed',  'has_nutrition / approved proposals decided in period', 200)
ON CONFLICT (kpi_id) DO UPDATE SET
  kpi_name = EXCLUDED.kpi_name, category = EXCLUDED.category, unit = EXCLUDED.unit,
  agg_rule = EXCLUDED.agg_rule, source = EXCLUDED.source, definition = EXCLUDED.definition,
  sort_order = EXCLUDED.sort_order;

-- Demo-only supplementary indicator kept for the survey walkthrough
INSERT INTO org.kpi (kpi_id, kpi_name, category, unit, agg_rule, source, definition, sort_order) VALUES
  ('KPI 12s','— of whom sustained users (supplementary)', 'Product Development', 'people', 'count_distinct', 'survey', 'DEMO: distinct respondents with use_freq >= 5', 125)
ON CONFLICT (kpi_id) DO NOTHING;

UPDATE org.kpi SET parent_kpi_id = left(kpi_id, length(kpi_id) - 1)
WHERE kpi_id ~ '^KPI [0-9]+[as]$' AND parent_kpi_id IS NULL;

UPDATE org.kpi SET category_code = CASE category
  WHEN 'Research Outputs' THEN 'research_outputs'
  WHEN 'Training and Capacity Building' THEN 'training_and_capacity_building'
  WHEN 'Product Development' THEN 'product_development'
  WHEN 'Recognition and Reputation' THEN 'recognition_and_reputation'
  WHEN 'Society Impact and Inclusion' THEN 'society_impact_and_inclusion' END
WHERE category_code IS NULL;

UPDATE org.kpi SET unit_type = CASE
  WHEN unit = '%' THEN 'percentage' WHEN unit = 'ratio' THEN 'rate' ELSE 'count' END
WHERE unit_type IS NULL;

-- The view with warehouse-design names (for the API and docs). Created here only
-- when absent: 0012 appends evidence_ref_column, and replacing that view with
-- this narrower one on a rerun is "cannot drop columns from view". 0012 is the
-- view's current shape and replaces it on every run.
DO $$
BEGIN
  IF to_regclass('kpi.definition') IS NULL THEN
    CREATE VIEW kpi.definition AS
    SELECT kpi_id, kpi_id AS code, parent_kpi_id, category, category_code, kpi_name AS name,
           unit, unit_type, agg_rule AS aggregation_method, source, result_type, dedup_key,
           filter_expr, numerator_expr, denominator_expr, weight_expr, evidence_type,
           owner_program_id, reporting_frequency, effective_from, effective_to,
           data_source, calculation_rule, definition, sort_order
    FROM org.kpi;
  END IF;
END $$;

-- -----------------------------------------------------------------------------
-- Targets (org_schema.sql, unchanged) and the 2025 reported baseline
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.kpi_target (
  kpi_id    text NOT NULL REFERENCES org.kpi(kpi_id),
  level     text NOT NULL CHECK (level IN ('project','program','institution')),
  entity_id text NOT NULL DEFAULT '*',
  year      int  NOT NULL,
  target    numeric NOT NULL,
  PRIMARY KEY (kpi_id, level, entity_id, year)
);
ALTER TABLE org.kpi_target ADD COLUMN IF NOT EXISTS cumulative boolean NOT NULL DEFAULT false;

CREATE TABLE IF NOT EXISTS kpi.reported_baseline (   -- the 2025 CSV as supplied
  kpi_id         text NOT NULL REFERENCES org.kpi(kpi_id),
  year           int  NOT NULL,
  reported_value numeric,
  note           text,
  PRIMARY KEY (kpi_id, year)
);

-- Admin metrics (org_schema.sql): program-owned typed totals, still accepted
-- as an input door for KPIs with no feed yet.
CREATE TABLE IF NOT EXISTS org.admin_metrics (
  kpi_id      text NOT NULL REFERENCES org.kpi(kpi_id),
  program_id  text NOT NULL REFERENCES org.program(program_id),
  project_id  text REFERENCES org.project(project_id),
  year        int  NOT NULL,
  numerator   numeric NOT NULL,
  denominator numeric,
  note        text
);
CREATE UNIQUE INDEX IF NOT EXISTS admin_metrics_uniq
  ON org.admin_metrics (kpi_id, program_id, year, coalesce(project_id, ''));

-- -----------------------------------------------------------------------------
-- Versioned mapping (framework §10.1). ssv.kpi_map (0002) describes which
-- survey VARIABLES evidence a KPI; kpi.mapping says which PROJECT INDICATOR
-- (a source table + filter on one project) contributes to which KPI, from
-- when, with what weight. The exclusion constraint forbids overlapping
-- effective ranges for the same indicator→KPI pair.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kpi.project_indicator (
  indicator_id   text PRIMARY KEY,           -- e.g. 'BASICS2:training_participants'
  project_id     text NOT NULL REFERENCES org.project(project_id),
  name           text NOT NULL,
  source_table   text NOT NULL,              -- 'kobo.submission' | 'feed.student' | 'pub.record' …
  source_filter  text,                       -- SQL predicate narrowing the table to this indicator
  unit           text
);

CREATE TABLE IF NOT EXISTS kpi.mapping (
  mapping_id     bigserial PRIMARY KEY,
  indicator_id   text NOT NULL REFERENCES kpi.project_indicator(indicator_id),
  kpi_id         text NOT NULL REFERENCES org.kpi(kpi_id),
  aggregation_weight numeric NOT NULL DEFAULT 1,
  effective_from date NOT NULL,
  effective_to   date,
  mapping_status text NOT NULL DEFAULT 'draft' CHECK (mapping_status IN ('draft','validated','retired')),
  validated_by   text,
  validated_at   timestamptz,
  note           text,
  EXCLUDE USING gist (indicator_id WITH =, kpi_id WITH =,
                      daterange(effective_from, coalesce(effective_to, DATE '9999-12-31'), '[]') WITH &&)
);

-- -----------------------------------------------------------------------------
-- Calculation runs and outputs
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kpi.calc_run (
  calc_run_id  bigserial PRIMARY KEY,
  started_at   timestamptz NOT NULL DEFAULT now(),
  finished_at  timestamptz,
  status       text NOT NULL DEFAULT 'running' CHECK (status IN ('running','succeeded','failed')),
  period_from  text REFERENCES org.reporting_period(period_id),
  period_to    text REFERENCES org.reporting_period(period_id),
  triggered_by text,
  notes        jsonb
);

CREATE TABLE IF NOT EXISTS kpi.project_contribution (
  contribution_id    bigserial PRIMARY KEY,
  calc_run_id        bigint NOT NULL REFERENCES kpi.calc_run(calc_run_id),
  project_id         text NOT NULL REFERENCES org.project(project_id),
  kpi_id             text NOT NULL REFERENCES org.kpi(kpi_id),
  period_id          text NOT NULL REFERENCES org.reporting_period(period_id),
  value              numeric NOT NULL,
  numerator          numeric,
  denominator        numeric,
  weight_sum         numeric,                 -- Σw for weighted averages
  record_count       int NOT NULL DEFAULT 0,  -- rows that passed validation and dedup
  excluded_flagged   int NOT NULL DEFAULT 0,
  excluded_duplicate int NOT NULL DEFAULT 0,
  approval_status    text NOT NULL DEFAULT 'draft' CHECK (approval_status IN ('draft','validated','approved')),
  UNIQUE (calc_run_id, project_id, kpi_id, period_id)
);
CREATE INDEX IF NOT EXISTS project_contribution_lookup_idx ON kpi.project_contribution (kpi_id, period_id, project_id);

-- The drill-down: every source record that was considered for a contribution
CREATE TABLE IF NOT EXISTS kpi.contribution_record (
  contribution_id  bigint NOT NULL REFERENCES kpi.project_contribution(contribution_id) ON DELETE CASCADE,
  result_type      text NOT NULL,             -- 'kobo_submission' | 'publication' | 'student' | 'thesis' | 'variety_release' | …
  source_table     text NOT NULL,
  source_record_id text NOT NULL,             -- kobo: asset_uid:sub_id ; pub: wos_uid ; feed: source_record_id
  entity_id        text,                      -- the dedup key value
  included         boolean NOT NULL,
  exclusion_reason text,                      -- NULL | 'flagged:<check>' | 'duplicate_of:<source_record_id>'
  PRIMARY KEY (contribution_id, source_table, source_record_id)
);
CREATE INDEX IF NOT EXISTS contribution_record_source_idx ON kpi.contribution_record (source_table, source_record_id);

-- Program (program_id set) and institution (program_id NULL) results
CREATE TABLE IF NOT EXISTS kpi.program_result (
  result_id           bigserial PRIMARY KEY,
  calc_run_id         bigint NOT NULL REFERENCES kpi.calc_run(calc_run_id),
  kpi_id              text NOT NULL REFERENCES org.kpi(kpi_id),
  program_id          text REFERENCES org.program(program_id),
  period_id           text NOT NULL REFERENCES org.reporting_period(period_id),
  value               numeric,                -- approved basis
  value_live          numeric,                -- all non-flagged contributions
  numerator           numeric,
  denominator         numeric,
  target              numeric,
  achievement_pct     numeric,
  performance_status  text NOT NULL DEFAULT 'no_target'
    CHECK (performance_status IN ('on_track','attention_required','off_track','no_target','no_data')),
  data_quality_status text NOT NULL DEFAULT 'clean' CHECK (data_quality_status IN ('clean','flagged')),
  approval_status     text NOT NULL DEFAULT 'draft' CHECK (approval_status IN ('draft','validated','approved'))
);
CREATE UNIQUE INDEX IF NOT EXISTS program_result_uniq
  ON kpi.program_result (calc_run_id, kpi_id, period_id, coalesce(program_id, ''));

-- Period snapshots for the budget / cost-per-outcome cards
CREATE TABLE IF NOT EXISTS kpi.period_snapshot (
  snapshot_id       bigserial PRIMARY KEY,
  kpi_id            text NOT NULL REFERENCES org.kpi(kpi_id),
  program_id        text REFERENCES org.program(program_id),
  project_id        text REFERENCES org.project(project_id),
  period_id         text NOT NULL REFERENCES org.reporting_period(period_id),
  outcome_actual    numeric, outcome_target numeric, outcome_unit text, outcome_as_of timestamptz,
  spend_actual      numeric, budget_allocated numeric, currency char(3) NOT NULL DEFAULT 'USD', finance_as_of timestamptz,
  cost_per_outcome_actual  numeric GENERATED ALWAYS AS (CASE WHEN outcome_actual > 0 THEN spend_actual / outcome_actual END) STORED,
  cost_per_outcome_planned numeric GENERATED ALWAYS AS (CASE WHEN outcome_target > 0 THEN budget_allocated / outcome_target END) STORED,
  created_at        timestamptz NOT NULL DEFAULT now()
);

-- Alerts (deliverable 6: underperforming indicators, delayed submissions,
-- data-quality issues) — rules are data so MELIA can tune thresholds
CREATE TABLE IF NOT EXISTS kpi.alert_rule (
  rule_id     text PRIMARY KEY,               -- 'performance' | 'delayed_submission' | 'open_flags'
  enabled     boolean NOT NULL DEFAULT true,
  params      jsonb NOT NULL DEFAULT '{}',    -- {"threshold_pct": 70} / {"grace_days": 14} / {"max_age_days": 30}
  description text
);
INSERT INTO kpi.alert_rule (rule_id, params, description) VALUES
  ('performance',        '{"threshold_pct": 70}', 'KPI figure below the threshold share of its annual target'),
  ('delayed_submission', '{"grace_days": 14}',    'No submission from a project within its reporting period plus grace'),
  ('open_flags',         '{"max_age_days": 30}',  'Data-quality findings open longer than max_age_days')
ON CONFLICT (rule_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS kpi.alert (
  alert_id    bigserial PRIMARY KEY,
  rule_id     text NOT NULL REFERENCES kpi.alert_rule(rule_id),
  calc_run_id bigint REFERENCES kpi.calc_run(calc_run_id),
  kpi_id      text REFERENCES org.kpi(kpi_id),
  program_id  text REFERENCES org.program(program_id),
  project_id  text REFERENCES org.project(project_id),
  period_id   text REFERENCES org.reporting_period(period_id),
  severity    text NOT NULL DEFAULT 'warning' CHECK (severity IN ('info','warning','critical')),
  message     text NOT NULL,
  raised_at   timestamptz NOT NULL DEFAULT now(),
  resolved_at timestamptz
);

-- -----------------------------------------------------------------------------
-- Workflow tables from access-control-poc (users live in auth.*, 0006)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kpi.admin_record (
  record_id    text PRIMARY KEY,
  project_id   text NOT NULL REFERENCES org.project(project_id),
  kpi_id       text NOT NULL REFERENCES org.kpi(kpi_id),
  period       text NOT NULL,
  value        numeric NOT NULL,
  female       numeric,
  evidence_ref text,
  status       text NOT NULL CHECK (status IN ('entered','validated','rejected')),
  entered_by   text NOT NULL,
  entered_at   timestamptz NOT NULL,
  validated_by text,
  validated_at timestamptz,
  note         text
);

-- Data-quality findings (framework §13 flags; access-control `finding`)
CREATE TABLE IF NOT EXISTS kpi.finding (
  finding_id   text PRIMARY KEY,
  source       text NOT NULL,                 -- 'checks.sql:4' | 'engine' | 'reconcile' …
  "check"      text NOT NULL,
  program_id   text REFERENCES org.program(program_id),
  project_id   text REFERENCES org.project(project_id),
  source_table text,
  source_record_id text,
  description  text NOT NULL,
  disposition  text NOT NULL DEFAULT 'open'
    CHECK (disposition IN ('open','under_review','resolved','accepted','confirmed','excluded','not_staff')),
  raised_at    timestamptz NOT NULL DEFAULT now(),
  decided_by   text,
  decided_at   timestamptz,
  resolution_note text
);
CREATE INDEX IF NOT EXISTS finding_open_idx ON kpi.finding (raised_at) WHERE disposition IN ('open','under_review');

CREATE TABLE IF NOT EXISTS kpi.period_approval (
  program_id  text NOT NULL REFERENCES org.program(program_id),
  period      text NOT NULL,
  status      text NOT NULL CHECK (status IN ('draft','approved')),
  approved_by text,
  approved_at timestamptz,
  PRIMARY KEY (program_id, period)
);

-- Published values by basis (access-control kpi_value); written by the engine
CREATE TABLE IF NOT EXISTS kpi.kpi_value (
  basis     text NOT NULL CHECK (basis IN ('live','approved')),
  kpi_id    text NOT NULL REFERENCES org.kpi(kpi_id),
  level     text NOT NULL CHECK (level IN ('project','program','institution')),
  entity_id text NOT NULL,                    -- project_id / program_id / '*'
  period    text NOT NULL,
  value     numeric NOT NULL,
  numerator numeric, denominator numeric,
  calc_run_id bigint REFERENCES kpi.calc_run(calc_run_id),
  PRIMARY KEY (basis, kpi_id, level, entity_id, period)
);

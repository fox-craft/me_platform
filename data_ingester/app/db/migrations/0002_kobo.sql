-- =============================================================================
-- 0002_kobo.sql — KoboToolbox landing layer (deliverable 4, field-survey door)
--
-- Moved verbatim from ssv-warehouse/schema.sql (helpers, kobo.asset,
-- kobo.asset_version, kobo.submission with the generated spine, sync_state,
-- reconcile_log, ssv.answers_long, ssv.crosswalk, ssv.kpi_map), plus:
--   * kobo.asset.project_id            (from org_schema.sql)
--   * kobo.submission.batch_id / arrival_path   (stg.load_batch envelope)
--   * kobo.repeat                       repeat groups unpacked, any depth
--                                       ("no data loss for nested/repeat-group
--                                       structures")
--   * kobo.attachment                   media index (object-storage key)
--   * kobo.inbox                        REST-service push receiver; the puller
--                                       remains the only writer of kobo.submission
--                                       (pattern from the walkthrough's kobo_inbox)
-- Idempotent.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS kobo;    -- raw landing layer
CREATE SCHEMA IF NOT EXISTS ssv;     -- standardized survey vocabulary views + helpers

-- -----------------------------------------------------------------------------
-- Helper functions (IMMUTABLE so they are usable in generated columns/indexes)
-- -----------------------------------------------------------------------------

-- Extract a text value at a 'group/subgroup/variable' path.
-- Kobo's REST API (v2, JSON) returns FLAT keys that contain slashes
-- ('adm/adm_consent' is one key), while nested jsonb appears when data has
-- been converted from other sources. Try the flat key first, then the path.
CREATE OR REPLACE FUNCTION ssv.txt(data jsonb, path text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT coalesce(data ->> path, data #>> string_to_array(path, '/'))
$$;

-- Numeric extraction with reserved-code handling:
-- -97 (N/A), -98 (refused), -99 (don't know) -> NULL.
-- Non-numeric garbage -> NULL rather than an error.
CREATE OR REPLACE FUNCTION ssv.num(data jsonb, path text)
RETURNS numeric LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT CASE
    WHEN v ~ '^-?[0-9]+(\.[0-9]+)?$' AND v::numeric NOT IN (-97, -98, -99)
      THEN v::numeric
    ELSE NULL
  END
  FROM (SELECT ssv.txt(data, path) AS v) s
$$;

-- Raw code companion: the reserved code at a path, if one is present.
CREATE OR REPLACE FUNCTION ssv.code(data jsonb, path text)
RETURNS int LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT CASE
    WHEN v IN ('-97','-98','-99') THEN v::int
    ELSE NULL
  END
  FROM (SELECT ssv.txt(data, path) AS v) s
$$;

-- select_multiple: Kobo stores 'opt_a opt_b opt_c' -> text[].
CREATE OR REPLACE FUNCTION ssv.multi(data jsonb, path text)
RETURNS text[] LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT CASE
    WHEN v IS NULL OR v = '' THEN NULL
    ELSE string_to_array(v, ' ')
  END
  FROM (SELECT ssv.txt(data, path) AS v) s
$$;

-- Yes/No harmonizer: accepts yes/no, 1/0, true/false (any case) -> boolean.
CREATE OR REPLACE FUNCTION ssv.yn(data jsonb, path text)
RETURNS boolean LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT CASE lower(coalesce(ssv.txt(data, path), ''))
    WHEN 'yes' THEN true  WHEN '1' THEN true  WHEN 'true'  THEN true
    WHEN 'no'  THEN false WHEN '0' THEN false WHEN 'false' THEN false
    ELSE NULL
  END
$$;

-- Timestamp wrapper. text::timestamptz is only STABLE (depends on the session
-- TimeZone), so it cannot sit in a generated column. Kobo submission times are
-- ISO-8601; we anchor zoneless values to UTC explicitly, which makes the
-- expression deterministic and safe to declare IMMUTABLE.
CREATE OR REPLACE FUNCTION ssv.ts_utc(v text)
RETURNS timestamptz LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT CASE
    WHEN v IS NULL OR v = '' THEN NULL
    WHEN v ~ '(Z|[+-][0-9]{2}:?[0-9]{2})$' THEN v::timestamptz
    ELSE (v || '+00')::timestamptz
  END
$$;

-- -----------------------------------------------------------------------------
-- Form registry: one row per Kobo asset (form) synced into the warehouse.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kobo.asset (
  asset_uid   text PRIMARY KEY,          -- Kobo asset UID (aBcD1234...)
  survey_code text NOT NULL,             -- vocabulary source code (e.g. EF2, FBL)
  title       text,
  vocab_version text,                    -- vocabulary version the form was built from
  notes       text
);

-- Form-version map: group paths can change between deployments; record them.
CREATE TABLE IF NOT EXISTS kobo.asset_version (
  asset_uid   text NOT NULL REFERENCES kobo.asset(asset_uid),
  version_uid text NOT NULL,             -- Kobo __version__
  deployed_at timestamptz,
  path_changes jsonb,                    -- {'old/path': 'new/path', ...} if any
  PRIMARY KEY (asset_uid, version_uid)
);

-- -----------------------------------------------------------------------------
-- Raw submissions. One row per submission; jsonb is the audit-grade source.
-- sub_id/_id is inserted by the sync script (not generated) so it can carry
-- the primary key; analytic fields below are STORED generated columns.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kobo.submission (
  asset_uid    text   NOT NULL REFERENCES kobo.asset(asset_uid),
  sub_id       bigint NOT NULL,          -- Kobo _id (stable per asset)
  data         jsonb  NOT NULL,
  fetched_at   timestamptz NOT NULL DEFAULT now(),

  -- universal Kobo metadata --------------------------------------------------
  sub_uuid     text        GENERATED ALWAYS AS (data->>'_uuid') STORED,
  submitted_at timestamptz GENERATED ALWAYS AS (ssv.ts_utc(data->>'_submission_time')) STORED,
  version_uid  text        GENERATED ALWAYS AS (data->>'__version__') STORED,
  sub_status   text        GENERATED ALWAYS AS (data->>'_status') STORED,

  -- template-core spine (paths fixed by the template convention: module = group)
  -- Legacy forms whose paths differ are served by crosswalk views instead.
  enum_id      text GENERATED ALWAYS AS (ssv.txt(data, 'adm/adm_enum_id')) STORED,
  consent      boolean GENERATED ALWAYS AS (ssv.yn(data, 'adm/adm_consent')) STORED,
  adm1         text GENERATED ALWAYS AS (ssv.txt(data, 'adm/adm_adm1')) STORED,
  adm2         text GENERATED ALWAYS AS (ssv.txt(data, 'adm/adm_adm2')) STORED,
  study_arm    text GENERATED ALWAYS AS (ssv.txt(data, 'adm/adm_study_arm')) STORED,
  rsp_key      text GENERATED ALWAYS AS (
                 coalesce(ssv.txt(data, 'rsp/rsp_program_id'),
                          ssv.txt(data, 'rsp/rsp_roster_id')) ) STORED,
  rsp_sex      text GENERATED ALWAYS AS (ssv.txt(data, 'rsp/rsp_sex')) STORED,

  PRIMARY KEY (asset_uid, sub_id)
);

CREATE INDEX IF NOT EXISTS submission_submitted_at_idx ON kobo.submission (submitted_at);
CREATE INDEX IF NOT EXISTS submission_rsp_key_idx      ON kobo.submission (rsp_key);
CREATE INDEX IF NOT EXISTS submission_adm2_idx         ON kobo.submission (adm2);
CREATE INDEX IF NOT EXISTS submission_data_gin_idx     ON kobo.submission USING gin (data jsonb_path_ops);

-- -----------------------------------------------------------------------------
-- Sync bookmark: last _id pulled per asset (incremental extraction).
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kobo.sync_state (
  asset_uid    text PRIMARY KEY REFERENCES kobo.asset(asset_uid),
  last_sub_id  bigint NOT NULL DEFAULT 0,
  last_run_at  timestamptz,
  last_run_n   int
);

-- -----------------------------------------------------------------------------
-- Reconciliation log: one row per `kobo_sync.py --reconcile` check per asset.
-- Compares the source's submission count (Kobo's ?limit=1 "count") with the
-- warehouse count. Equal counts + idempotent upsert = no omissions and no
-- duplicates; a mismatch names the asset that needs a --full pass. Deletions
-- at the source show up as warehouse > source (the raw layer keeps them).
-- The dashboard's "reconciled" indicator reads the latest row per asset.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS kobo.reconcile_log (
  id               bigserial PRIMARY KEY,
  asset_uid        text NOT NULL REFERENCES kobo.asset(asset_uid),
  checked_at       timestamptz NOT NULL DEFAULT now(),
  source_count     int NOT NULL,
  warehouse_count  int NOT NULL,
  ok               boolean GENERATED ALWAYS AS (source_count = warehouse_count) STORED
);
CREATE INDEX IF NOT EXISTS reconcile_log_asset_idx ON kobo.reconcile_log (asset_uid, checked_at DESC);

-- Latest reconciliation per asset (what a status panel shows).
CREATE OR REPLACE VIEW kobo.reconcile_status AS
SELECT DISTINCT ON (r.asset_uid)
       r.asset_uid, a.title, r.checked_at, r.source_count, r.warehouse_count, r.ok,
       r.source_count - r.warehouse_count AS missing_in_warehouse
FROM kobo.reconcile_log r
JOIN kobo.asset a USING (asset_uid)
ORDER BY r.asset_uid, r.checked_at DESC;

-- -----------------------------------------------------------------------------
-- Convenience: long/stacked view (one row per submission x top-level answer).
-- The typed module views from generate_views.py are the primary query surface;
-- this generic view supports 'show me everything for respondent X' queries.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW ssv.answers_long AS
SELECT s.asset_uid,
       a.survey_code,
       s.sub_id,
       s.rsp_key,
       s.submitted_at,
       kv.key   AS kobo_path,
       kv.value AS raw_value
FROM kobo.submission s
JOIN kobo.asset a USING (asset_uid),
LATERAL jsonb_each_text(s.data) kv
WHERE kv.key NOT LIKE '\_%'          -- drop Kobo metadata keys (_id, _uuid, ...)
  AND kv.key NOT LIKE 'formhub%'
  AND kv.key NOT LIKE 'meta%'
  AND kv.key NOT IN ('start', 'end', 'today', 'deviceid', 'username', 'phonenumber', 'audit');  -- Kobo meta questions

-- =============================================================================
-- v1.1 additions: KPI mapping + crosswalk registry (re-runnable)
-- =============================================================================

-- The crosswalk as data, so coverage checks can run as SQL.
-- Load/refresh from crosswalk.csv:
--   \copy ssv.crosswalk FROM 'crosswalk.csv' WITH (FORMAT csv, HEADER true)
CREATE TABLE IF NOT EXISTS ssv.crosswalk (
  module       text NOT NULL,
  variable     text NOT NULL,
  kobo_path    text NOT NULL,
  repeat_group text,
  pg_type      text NOT NULL,
  scale        text,
  keep_code    text,
  description  text,
  PRIMARY KEY (variable, kobo_path)
);

-- KPI mapping: the KPI-Vocabulary Crosswalk as a queryable table.
-- One row per (KPI, canonical variable) link, with the relationship type.
-- This is the bridge the dashboard uses to drill from a KPI figure to the
-- survey variables and source records that evidence it. Not a label on
-- questions: many variables serve one KPI, one variable serves many KPIs.
CREATE TABLE IF NOT EXISTS ssv.kpi_map (
  kpi_id       text NOT NULL,       -- e.g. 'KPI 6', 'KPI 6a'
  kpi_name     text NOT NULL,
  relationship text NOT NULL CHECK (relationship IN
                 ('direct_source', 'disaggregator', 'contributing_evidence')),
  module       text NOT NULL,
  variable     text NOT NULL,       -- canonical vocabulary variable
  note         text,
  PRIMARY KEY (kpi_id, variable)
);

INSERT INTO ssv.kpi_map (kpi_id, kpi_name, relationship, module, variable, note) VALUES
  ('KPI 4a', '% PhD/MSc students who are female',        'disaggregator',        'rsp', 'rsp_sex', 'Registry sex field aligned to vocabulary coding'),
  ('KPI 5a', '% theses accepted by female students',     'disaggregator',        'rsp', 'rsp_sex', NULL),
  ('KPI 6',  'Delivery partners trained',                'direct_source',        'exp', 'exp_training', 'Receipt side; dedupe by rsp_program_id (COUNT DISTINCT)'),
  ('KPI 6',  'Delivery partners trained',                'direct_source',        'pro', 'pro_given_training', 'Delivery side'),
  ('KPI 6',  'Delivery partners trained',                'direct_source',        'mon', 'mon_reg_total', 'Dashboard-verified agent activity counts'),
  ('KPI 6',  'Delivery partners trained',                'direct_source',        'use', 'use_supported_n', 'Dissemination reach'),
  ('KPI 6',  'Delivery partners trained',                'direct_source',        'exp', 'exp_training_named', 'Named project trainings attended (library-block forms)'),
  ('KPI 6a', '% delivery partners trained female',       'disaggregator',        'rsp', 'rsp_sex', 'Also mon _m/_f count pattern'),
  ('KPI 6a', '% delivery partners trained female',       'direct_source',        'mon', 'mon_reg_f', 'Numerator from sex-disaggregated counts'),
  ('KPI 7',  'National scientists trained',              'direct_source',        'exp', 'exp_training_named', 'Same archetype, scientist population'),
  ('KPI 7a', '% national scientists trained female',     'disaggregator',        'rsp', 'rsp_sex', NULL),
  ('KPI 8',  'Varieties released',                       'contributing_evidence','frm', 'frm_varieties', 'Released varieties observed in farmers'' fields'),
  ('KPI 8',  'Varieties released',                       'contributing_evidence','frm', 'frm_seed_system', NULL),
  ('KPI 9',  'Average % yield-related genetic gain',     'contributing_evidence','frm', 'frm_area_yield', 'On-farm corroboration of trial estimates'),
  ('KPI 9',  'Average % yield-related genetic gain',     'contributing_evidence','out', 'out_yield_change', NULL),
  ('KPI 11', 'Innovations in TAAT e-Catalogue',          'contributing_evidence','kn',  'kn_tool_aware', 'Field awareness of catalogued innovations'),
  ('KPI 12', 'Innovations taken on by scaling partners', 'direct_source',        'use', 'use_ever_own', 'Define "taken on" before wiring calculation'),
  ('KPI 12', 'Innovations taken on by scaling partners', 'direct_source',        'use', 'use_freq', 'Sustained use (S9)'),
  ('KPI 12', 'Innovations taken on by scaling partners', 'direct_source',        'exp', 'exp_registered', NULL),
  ('KPI 12', 'Innovations taken on by scaling partners', 'direct_source',        'out', 'out_practice_audit', 'Probed practice verification'),
  ('KPI 14', 'Active collaborations with scaling partners','contributing_evidence','mon','mon_cascade', 'Verified partner-agent activity evidences "active"'),
  ('KPI 18', '% proposals with gender/youth/inclusion',  'contributing_evidence','gen', 'gen_decider', 'Field measurement of inclusion components'),
  ('KPI 18', '% proposals with gender/youth/inclusion',  'contributing_evidence','rsp', 'rsp_sex', NULL),
  ('KPI 19', '% proposals with adaptation/mitigation',   'contributing_evidence','res', 'res_shock_12m', NULL),
  ('KPI 19', '% proposals with adaptation/mitigation',   'contributing_evidence','out', 'out_practice_prevent', 'CSA/prevention practice adoption'),
  ('KPI 20', '% proposals with nutrition and health',    'contributing_evidence','fsn', 'fsn_hunger_months', NULL),
  ('KPI 20', '% proposals with nutrition and health',    'contributing_evidence','out', 'out_impact_nutrition', NULL)
ON CONFLICT (kpi_id, variable) DO UPDATE
  SET kpi_name = EXCLUDED.kpi_name,
      relationship = EXCLUDED.relationship,
      module = EXCLUDED.module,
      note = EXCLUDED.note;

-- =============================================================================
-- Additions for the M&E platform
-- =============================================================================

-- Link forms into the hierarchy (NULL = not project-scoped; excluded from KPIs)
ALTER TABLE kobo.asset ADD COLUMN IF NOT EXISTS
  project_id text REFERENCES org.project(project_id);

-- Batch envelope on the raw table
ALTER TABLE kobo.submission ADD COLUMN IF NOT EXISTS batch_id     bigint REFERENCES stg.load_batch(batch_id);
ALTER TABLE kobo.submission ADD COLUMN IF NOT EXISTS arrival_path text NOT NULL DEFAULT 'pull'
  CHECK (arrival_path IN ('push','pull','backfill'));
ALTER TABLE kobo.submission ADD COLUMN IF NOT EXISTS submitted_by text
  GENERATED ALWAYS AS (data->>'_submitted_by') STORED;
CREATE INDEX IF NOT EXISTS submission_asset_time_idx ON kobo.submission (asset_uid, submitted_at);
CREATE INDEX IF NOT EXISTS submission_submitted_by_idx ON kobo.submission (submitted_by);
CREATE INDEX IF NOT EXISTS submission_batch_idx ON kobo.submission (batch_id);

-- Repeat groups: one row per repeat instance at any depth. Populated by
-- me_platform.ingest.kobo.repeats from the raw jsonb; the crosswalk views
-- (0007) keep serving the flat spine, this table serves the acceptance test
-- "repeat-row count = repeat count in submission JSON".
CREATE TABLE IF NOT EXISTS kobo.repeat (
  asset_uid    text   NOT NULL,
  sub_id       bigint NOT NULL,
  repeat_path  text   NOT NULL,          -- 'participants' or 'sessions/attendees'
  repeat_index int    NOT NULL,          -- 0-based within its parent instance
  parent_index int    NOT NULL DEFAULT -1,  -- -1 = top-level; else index within the parent repeat
  data         jsonb  NOT NULL,
  PRIMARY KEY (asset_uid, sub_id, repeat_path, parent_index, repeat_index),
  FOREIGN KEY (asset_uid, sub_id) REFERENCES kobo.submission(asset_uid, sub_id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS repeat_path_idx ON kobo.repeat (asset_uid, repeat_path);

-- Attachments: index of media fetched from Kobo into object storage
CREATE TABLE IF NOT EXISTS kobo.attachment (
  asset_uid     text   NOT NULL,
  sub_id        bigint NOT NULL,
  question_path text   NOT NULL,
  filename      text,
  media_type    text,
  storage_key   text   NOT NULL,         -- s3://… or local path
  bytes         bigint,
  fetched_at    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (asset_uid, sub_id, question_path),
  FOREIGN KEY (asset_uid, sub_id) REFERENCES kobo.submission(asset_uid, sub_id) ON DELETE CASCADE
);

-- Push receiver: a Kobo REST Service POSTs each finalised submission here.
-- me_platform.ingest.kobo.push writes this table; the sync step promotes rows
-- into kobo.submission (upsert on asset_uid, sub_id) so the raw table has one
-- writer and push/pull are reconciled by the same reconcile_log.
CREATE TABLE IF NOT EXISTS kobo.inbox (
  inbox_id    bigserial PRIMARY KEY,
  asset_uid   text   NOT NULL,
  sub_id      bigint,                    -- Kobo _id when present in the payload
  sub_uuid    text,
  data        jsonb  NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  promoted_at timestamptz,
  error       text
);
CREATE INDEX IF NOT EXISTS inbox_pending_idx ON kobo.inbox (received_at) WHERE promoted_at IS NULL;

-- =============================================================================
-- 0004_feed.sql — register feeds (the second door of deliverable 4)
--
-- One table per register-type source, all sharing the stg.load_batch envelope
-- and the (batch_id, source_record_id, payload) shape so a connector is only
-- an extract() function. In the PoC these are filled by me_platform.synth;
-- swapping a simulated feed for a real one changes the connector, not the DDL.
--
-- Every table carries project_id/program_id codes from org.* so the engine
-- (0005) can attribute records without a second lookup. Records that fail
-- validation stay here and are flagged in kpi.finding; nothing is deleted.
-- Idempotent.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS feed;

-- Common columns (repeated explicitly per table; PostgreSQL has no mixins):
--   batch_id, source_record_id, source_system, extracted_at, payload

-- KPI 4 / 4a — students enrolled;  KPI 5 / 5a — theses accepted
CREATE TABLE IF NOT EXISTS feed.student (
  source_record_id text PRIMARY KEY,           -- registry student id
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'cdo_registry',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  degree         text NOT NULL CHECK (degree IN ('PhD','MSc')),
  sex            text,
  nationality    char(3) REFERENCES org.country(country_code),
  university     text,
  enrolled_on    date NOT NULL,
  thesis_accepted_on date,                      -- NULL until accepted (KPI 5)
  thesis_ref     text,                          -- evidence: thesis record
  payload        jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS student_enrolled_idx ON feed.student (enrolled_on);
CREATE INDEX IF NOT EXISTS student_accepted_idx ON feed.student (thesis_accepted_on);

-- KPI 7 / 7a — national scientists trained (register alternative to Kobo forms)
CREATE TABLE IF NOT EXISTS feed.training_attendance (
  source_record_id text PRIMARY KEY,
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'cdo_registry',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  course_code    text NOT NULL,
  course_date    date NOT NULL,
  country_code   char(3) REFERENCES org.country(country_code),
  attendee_hash  text NOT NULL,                 -- sha256(normalised name + email); dedup key
  attendee_role  text NOT NULL DEFAULT 'national_scientist',
  sex            text,
  organisation_id text REFERENCES org.organisation(org_id),
  payload        jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS training_attendance_hash_idx ON feed.training_attendance (attendee_hash);

-- KPI 8 — varieties released
CREATE TABLE IF NOT EXISTS feed.variety_release (
  source_record_id text PRIMARY KEY,
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'variety_registry',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  variety_id     text NOT NULL,                 -- dedup key across programs
  variety_name   text,
  commodity_id   text REFERENCES org.commodity(commodity_id),
  country_code   char(3) REFERENCES org.country(country_code),
  released_on    date NOT NULL,
  gazette_ref    text,                          -- evidence: gazette notice
  payload        jsonb NOT NULL DEFAULT '{}'
);

-- KPI 9 — genetic gain estimates (one row per crop x year x trial set)
CREATE TABLE IF NOT EXISTS feed.genetic_gain (
  source_record_id text PRIMARY KEY,
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'breeding_dms',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  commodity_id   text NOT NULL REFERENCES org.commodity(commodity_id),
  year           int  NOT NULL,
  gain_pct       numeric NOT NULL,              -- x_i
  trial_count    int NOT NULL CHECK (trial_count > 0),   -- weight w_i
  report_ref     text,
  payload        jsonb NOT NULL DEFAULT '{}'
);

-- KPI 10 — genebank (Crop Trust) performance compliance, latest-status
CREATE TABLE IF NOT EXISTS feed.genebank_assessment (
  source_record_id text PRIMARY KEY,
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'genebank_qms',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  program_id     text REFERENCES org.program(program_id),
  assessed_on    date NOT NULL,
  compliance_pct numeric NOT NULL CHECK (compliance_pct BETWEEN 0 AND 100),
  validated      boolean NOT NULL DEFAULT false,
  report_ref     text,
  payload        jsonb NOT NULL DEFAULT '{}'
);

-- KPI 11 — innovations in the TAAT e-Catalogue
CREATE TABLE IF NOT EXISTS feed.taat_catalogue (
  source_record_id text PRIMARY KEY,           -- catalogue entry id
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'taat_catalogue',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  innovation_id  text NOT NULL,                 -- dedup key
  innovation_name text,
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  catalogued_on  date NOT NULL,
  catalogue_url  text,
  payload        jsonb NOT NULL DEFAULT '{}'
);

-- KPI 12 — innovations taken on by scaling partners
CREATE TABLE IF NOT EXISTS feed.innovation_adoption (
  source_record_id text PRIMARY KEY,
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'partnership_register',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  innovation_id  text NOT NULL,                 -- dedup key (innovation counted once)
  partner_org_id text REFERENCES org.organisation(org_id),
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  adopted_on     date NOT NULL,
  agreement_ref  text,
  payload        jsonb NOT NULL DEFAULT '{}'
);

-- KPI 13 (ARIs) and KPI 14 (scaling partners, active-in-period)
CREATE TABLE IF NOT EXISTS feed.collaboration (
  source_record_id text PRIMARY KEY,           -- agreement id
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'partnership_register',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  partner_org_id text NOT NULL REFERENCES org.organisation(org_id),
  partner_type   text NOT NULL,                 -- 'ari' | 'scaling_partner' | …
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  start_date     date NOT NULL,
  end_date       date,
  mou_ref        text,
  payload        jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS collaboration_partner_idx ON feed.collaboration (partner_org_id, partner_type);

-- KPI 15 awards; KPI 16 invitations; KPI 17 policy engagements
CREATE TABLE IF NOT EXISTS feed.engagement (
  source_record_id text PRIMARY KEY,
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'engagement_register',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  engagement_type text NOT NULL CHECK (engagement_type IN ('award','invitation','policy_engagement')),
  event_id       text,                          -- dedup key for policy engagements
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  occurred_on    date NOT NULL,
  country_code   char(3) REFERENCES org.country(country_code),
  counterpart    text,                          -- awarding body / host / policy-maker office
  staff_id       text REFERENCES org.staff(staff_id),
  evidence_ref   text,
  payload        jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS engagement_type_date_idx ON feed.engagement (engagement_type, occurred_on);

-- KPI 18 / 19 / 20 — approved proposals with inclusion flags (one denominator)
CREATE TABLE IF NOT EXISTS feed.proposal (
  source_record_id text PRIMARY KEY,           -- grants-system proposal id
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'grants_pipeline',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  program_id     text REFERENCES org.program(program_id),
  project_id     text REFERENCES org.project(project_id),
  donor_org_id   text REFERENCES org.organisation(org_id),
  submitted_on   date NOT NULL,
  decided_on     date,
  status         text NOT NULL CHECK (status IN ('submitted','approved','rejected','withdrawn')),
  has_gysi       boolean NOT NULL DEFAULT false,      -- KPI 18 numerator
  has_climate    boolean NOT NULL DEFAULT false,      -- KPI 19 numerator
  has_nutrition  boolean NOT NULL DEFAULT false,      -- KPI 20 numerator
  amount_usd     numeric,
  payload        jsonb NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS proposal_status_idx ON feed.proposal (status, decided_on);

-- KPI 2 denominator when HR provides a headcount extract rather than
-- org.staff_assignment detail (either source works; the engine prefers staff)
CREATE TABLE IF NOT EXISTS feed.hr_headcount (
  source_record_id text PRIMARY KEY,
  batch_id       bigint REFERENCES stg.load_batch(batch_id),
  source_system  text NOT NULL DEFAULT 'hr',
  extracted_at   timestamptz NOT NULL DEFAULT now(),
  program_id     text REFERENCES org.program(program_id),
  as_of          date NOT NULL,
  irs_fte        numeric NOT NULL,
  payload        jsonb NOT NULL DEFAULT '{}'
);

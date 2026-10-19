-- =============================================================================
-- 0001_org.sql — the one reference model
--
-- Merges three earlier versions of the organisational hierarchy:
--   * ssv-warehouse/org_schema.sql   org.program / org.project (text codes,
--                                    start_year/end_year) — the base
--   * research-outputs-poc           org.staff / staff_assignment / staff_alias
--   * access-control-poc/seed.sql    project_finance, organisation,
--                                    project_partner, grant_agreement, status
-- and adds what the 20-KPI warehouse design needs: hubs, countries,
-- commodities, donors as organisations, validation_status/source_url so real
-- IITA reference data (seed/reference/) and demo codes (DEX, CSC…) can coexist.
--
-- Idempotent. Apply first; every later migration joins onto these tables.
-- =============================================================================
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS btree_gist;   -- exclusion constraints in 0005

CREATE SCHEMA IF NOT EXISTS org;
CREATE SCHEMA IF NOT EXISTS pub;   -- helper functions live here (used by org.staff)
CREATE SCHEMA IF NOT EXISTS stg;   -- load-batch envelope shared by every connector

-- -----------------------------------------------------------------------------
-- Helpers (from research-outputs-poc/pub_schema.sql)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION pub.norm(t text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT trim(regexp_replace(lower(public.unaccent('public.unaccent', coalesce(t, ''))), '[^a-z0-9]+', ' ', 'g'))
$$;

CREATE OR REPLACE FUNCTION pub.initials(given text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT string_agg(left(w, 1), '')
  FROM regexp_split_to_table(pub.norm(given), ' ') AS w
  WHERE w <> ''
$$;

-- -----------------------------------------------------------------------------
-- Load batches: one row per connector run, any source. Every staging table
-- carries batch_id so the staging monitor (0009: stg.v_batch_status) and the
-- deliverable-4 acceptance tests read one place.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stg.load_batch (
  batch_id      bigserial PRIMARY KEY,
  source_system text NOT NULL,           -- 'kobo' | 'wos' | 'feed:proposals' | 'synth:surveys' …
  arrival_path  text NOT NULL DEFAULT 'pull',   -- 'push' | 'pull' | 'backfill' | 'file'
  started_at    timestamptz NOT NULL DEFAULT now(),
  finished_at   timestamptz,
  status        text NOT NULL DEFAULT 'running' CHECK (status IN ('running','succeeded','failed')),
  row_count     integer,
  notes         jsonb
);
CREATE INDEX IF NOT EXISTS load_batch_source_idx ON stg.load_batch (source_system, started_at DESC);

-- -----------------------------------------------------------------------------
-- Geography: IITA's five regional hubs and ISO-3 countries
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.hub (
  hub_id    text PRIMARY KEY,            -- 'WA' | 'CA' | 'EA' | 'SA' | 'SAHEL'
  name      text NOT NULL,
  hub_city  text,
  source_url text
);

CREATE TABLE IF NOT EXISTS org.country (
  country_code char(3) PRIMARY KEY,      -- ISO 3166-1 alpha-3 (matches Country.code in the API)
  name        text NOT NULL,
  region      text,
  hub_id      text REFERENCES org.hub(hub_id),
  centroid_lat numeric, centroid_lon numeric
);

-- -----------------------------------------------------------------------------
-- Hierarchy (base: ssv-warehouse org_schema.sql; extended)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.program (
  program_id  text PRIMARY KEY,           -- e.g. 'BREED-CAS' (real) or 'DEX' (demo)
  name        text NOT NULL,
  description text
);
ALTER TABLE org.program ADD COLUMN IF NOT EXISTS parent_program_id text REFERENCES org.program(program_id);
ALTER TABLE org.program ADD COLUMN IF NOT EXISTS theme             text;   -- CGIAR four-area grouping
ALTER TABLE org.program ADD COLUMN IF NOT EXISTS program_type      text NOT NULL DEFAULT 'research'
  CHECK (program_type IN ('research','support','demo'));
ALTER TABLE org.program ADD COLUMN IF NOT EXISTS validation_status text NOT NULL DEFAULT 'unverified'
  CHECK (validation_status IN ('unverified','validated','demo'));
ALTER TABLE org.program ADD COLUMN IF NOT EXISTS source_url        text;
ALTER TABLE org.program ADD COLUMN IF NOT EXISTS sort_order        int;

CREATE TABLE IF NOT EXISTS org.project (
  project_id  text PRIMARY KEY,           -- e.g. 'NEXTGEN' (real) or 'DEX-01' (demo)
  program_id  text NOT NULL REFERENCES org.program(program_id),
  name        text NOT NULL,
  start_year  int  NOT NULL,
  end_year    int  NOT NULL,
  description text,
  CHECK (end_year >= start_year)
);
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS start_date        date;
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS end_date          date;
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS status            text NOT NULL DEFAULT 'active'
  CHECK (status IN ('planned','active','closed'));
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS acronym           text;
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS program_inferred  boolean NOT NULL DEFAULT false;
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS validation_status text NOT NULL DEFAULT 'unverified'
  CHECK (validation_status IN ('unverified','validated','demo'));
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS source_url        text;
ALTER TABLE org.project ADD COLUMN IF NOT EXISTS lead_name         text;

CREATE TABLE IF NOT EXISTS org.project_country (
  project_id   text NOT NULL REFERENCES org.project(project_id),
  country_code char(3) NOT NULL REFERENCES org.country(country_code),
  PRIMARY KEY (project_id, country_code)
);

CREATE TABLE IF NOT EXISTS org.commodity (
  commodity_id text PRIMARY KEY,          -- 'cassava', 'yam', …
  name         text NOT NULL
);
CREATE TABLE IF NOT EXISTS org.project_commodity (
  project_id   text NOT NULL REFERENCES org.project(project_id),
  commodity_id text NOT NULL REFERENCES org.commodity(commodity_id),
  PRIMARY KEY (project_id, commodity_id)
);

-- -----------------------------------------------------------------------------
-- Organisations: partners, ARIs, NARS, donors, private sector (access-control
-- `organisation`, widened with the partner types the distinct-count KPIs need)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.organisation (
  org_id    text PRIMARY KEY,
  name      text NOT NULL,
  org_type  text NOT NULL,                -- 'nars' | 'ari' | 'scaling_partner' | 'delivery_partner'
                                          -- | 'private' | 'donor' | 'iita_internal' | 'regulator' | 'other'
  country_code char(3) REFERENCES org.country(country_code),
  source_url text,
  name_n    text GENERATED ALWAYS AS (pub.norm(name)) STORED
);
CREATE INDEX IF NOT EXISTS organisation_name_n_idx ON org.organisation (name_n);

CREATE TABLE IF NOT EXISTS org.project_partner (
  org_id     text NOT NULL REFERENCES org.organisation(org_id),
  project_id text NOT NULL REFERENCES org.project(project_id),
  PRIMARY KEY (org_id, project_id)
);

CREATE TABLE IF NOT EXISTS org.grant_agreement (
  grant_id             text PRIMARY KEY,
  donor_org_id         text NOT NULL REFERENCES org.organisation(org_id),
  project_id           text NOT NULL REFERENCES org.project(project_id),
  financial_visibility boolean NOT NULL DEFAULT false,   -- donor may see finance
  agreement_ref        text
);

CREATE TABLE IF NOT EXISTS org.project_finance (
  project_id      text NOT NULL REFERENCES org.project(project_id),
  year            int  NOT NULL,
  budget_usd      numeric NOT NULL,
  expenditure_usd numeric,
  currency        text NOT NULL DEFAULT 'USD',
  status          text NOT NULL,          -- 'provisional' | 'closed' …
  PRIMARY KEY (project_id, year)
);

-- -----------------------------------------------------------------------------
-- Staff registry (research-outputs-poc): KPI 2 denominator and author matching
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.staff (
  staff_id      text PRIMARY KEY,
  surname       text NOT NULL,
  given_names   text NOT NULL,
  sex           text,
  is_irs        boolean NOT NULL DEFAULT false,
  station       text,
  employed_from date NOT NULL,
  employed_to   date,
  orcid         text UNIQUE,
  researcher_id text,
  emails        text[] NOT NULL DEFAULT '{}',
  surname_n     text GENERATED ALWAYS AS (pub.norm(surname)) STORED,
  initials      text GENERATED ALWAYS AS (pub.initials(given_names)) STORED
);
CREATE INDEX IF NOT EXISTS staff_surname_idx ON org.staff (surname_n);

CREATE TABLE IF NOT EXISTS org.staff_assignment (
  staff_id    text NOT NULL REFERENCES org.staff(staff_id),
  program_id  text NOT NULL REFERENCES org.program(program_id),
  project_id  text REFERENCES org.project(project_id),
  from_date   date NOT NULL,
  to_date     date,
  fte         numeric NOT NULL DEFAULT 1 CHECK (fte > 0 AND fte <= 1)
);
CREATE UNIQUE INDEX IF NOT EXISTS staff_assignment_uniq
  ON org.staff_assignment (staff_id, program_id, coalesce(project_id, ''), from_date);

CREATE TABLE IF NOT EXISTS org.staff_alias (
  staff_id        text NOT NULL REFERENCES org.staff(staff_id),
  alias_surname_n text NOT NULL,
  alias_initials  text,
  source          text NOT NULL,
  confirmed_by    text,
  confirmed_at    timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS staff_alias_uniq
  ON org.staff_alias (staff_id, alias_surname_n, coalesce(alias_initials, ''));

-- -----------------------------------------------------------------------------
-- Reporting periods (quarters), used by kpi.* in 0005
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS org.reporting_period (
  period_id   text PRIMARY KEY,           -- '2026-Q3' or '2026'
  period_type text NOT NULL CHECK (period_type IN ('annual','quarterly','monthly')),
  year        int NOT NULL,
  quarter     int CHECK (quarter BETWEEN 1 AND 4),
  month       int CHECK (month BETWEEN 1 AND 12),
  start_date  date NOT NULL,
  end_date    date NOT NULL
);
INSERT INTO org.reporting_period (period_id, period_type, year, quarter, start_date, end_date)
SELECT format('%s-Q%s', y, q), 'quarterly', y, q,
       make_date(y, (q-1)*3+1, 1), (make_date(y, (q-1)*3+1, 1) + interval '3 months' - interval '1 day')::date
FROM generate_series(2019, 2030) y, generate_series(1, 4) q
ON CONFLICT DO NOTHING;
INSERT INTO org.reporting_period (period_id, period_type, year, start_date, end_date)
SELECT y::text, 'annual', y, make_date(y, 1, 1), make_date(y, 12, 31)
FROM generate_series(2019, 2030) y
ON CONFLICT DO NOTHING;

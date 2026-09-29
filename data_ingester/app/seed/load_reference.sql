-- load_reference.sql — loads seed/reference/*.csv into org.* (idempotent).
-- Run from the repository root:  psql "$PG_DSN" -f seed/load_reference.sql
-- (make seed does this). Uses \copy through temp tables so re-runs upsert.

\set ON_ERROR_STOP on

CREATE TEMP TABLE t_program (program_id text, name text, parent_program_id text, theme text, program_type text, sort_order int, validation_status text, source_url text);
\copy t_program FROM 'seed/reference/programs.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.program (program_id, name, parent_program_id, theme, program_type, sort_order, validation_status, source_url)
SELECT program_id, name, nullif(parent_program_id, ''), nullif(theme, ''), program_type, sort_order, validation_status, source_url
FROM t_program ORDER BY (parent_program_id = '') DESC, sort_order
ON CONFLICT (program_id) DO UPDATE SET name = EXCLUDED.name, parent_program_id = EXCLUDED.parent_program_id,
  theme = EXCLUDED.theme, program_type = EXCLUDED.program_type, sort_order = EXCLUDED.sort_order, source_url = EXCLUDED.source_url;

CREATE TEMP TABLE t_hub (hub_id text, name text, hub_city text, source_url text);
\copy t_hub FROM 'seed/reference/hubs.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.hub SELECT hub_id, name, nullif(hub_city, ''), source_url FROM t_hub
ON CONFLICT (hub_id) DO UPDATE SET name = EXCLUDED.name, hub_city = EXCLUDED.hub_city;

CREATE TEMP TABLE t_country (country_code char(3), name text, region text, hub_id text, centroid_lat numeric, centroid_lon numeric);
\copy t_country FROM 'seed/reference/countries.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.country SELECT * FROM t_country
ON CONFLICT (country_code) DO UPDATE SET name = EXCLUDED.name, region = EXCLUDED.region, hub_id = EXCLUDED.hub_id,
  centroid_lat = EXCLUDED.centroid_lat, centroid_lon = EXCLUDED.centroid_lon;

CREATE TEMP TABLE t_commodity (commodity_id text, name text);
\copy t_commodity FROM 'seed/reference/commodities.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.commodity SELECT * FROM t_commodity ON CONFLICT (commodity_id) DO UPDATE SET name = EXCLUDED.name;

CREATE TEMP TABLE t_org (org_id text, name text, org_type text, country_code text);
\copy t_org FROM 'seed/reference/organisations.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.organisation (org_id, name, org_type, country_code)
SELECT org_id, name, org_type, nullif(country_code, '') FROM t_org
ON CONFLICT (org_id) DO UPDATE SET name = EXCLUDED.name, org_type = EXCLUDED.org_type, country_code = EXCLUDED.country_code;

CREATE TEMP TABLE t_project (project_id text, name text, acronym text, program_id text, program_inferred boolean, start_year int, end_year int, status text, validation_status text, source_url text);
\copy t_project FROM 'seed/reference/projects.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.project (project_id, program_id, name, acronym, start_year, end_year, start_date, end_date, status, program_inferred, validation_status, source_url)
SELECT project_id, program_id, name, acronym, start_year, end_year, make_date(start_year, 1, 1), make_date(end_year, 12, 31),
       status, program_inferred, validation_status, source_url
FROM t_project
ON CONFLICT (project_id) DO UPDATE SET program_id = EXCLUDED.program_id, name = EXCLUDED.name, acronym = EXCLUDED.acronym,
  start_year = EXCLUDED.start_year, end_year = EXCLUDED.end_year, start_date = EXCLUDED.start_date, end_date = EXCLUDED.end_date,
  status = EXCLUDED.status, program_inferred = EXCLUDED.program_inferred, source_url = EXCLUDED.source_url;

CREATE TEMP TABLE t_pc (project_id text, country_code char(3));
\copy t_pc FROM 'seed/reference/project_countries.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.project_country SELECT * FROM t_pc ON CONFLICT DO NOTHING;

CREATE TEMP TABLE t_pd (project_id text, donor_org_id text);
\copy t_pd FROM 'seed/reference/project_donors.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.grant_agreement (grant_id, donor_org_id, project_id, financial_visibility)
SELECT project_id || ':' || donor_org_id, donor_org_id, project_id, false FROM t_pd
ON CONFLICT (grant_id) DO NOTHING;

CREATE TEMP TABLE t_pcm (project_id text, commodity_id text);
\copy t_pcm FROM 'seed/reference/project_commodities.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO org.project_commodity SELECT * FROM t_pcm ON CONFLICT DO NOTHING;

-- The 2025 KPI file as supplied (indexed values; see kpi-warehouse-design §4)
CREATE TEMP TABLE t_base (kpi_id text, year int, reported_value numeric, note text);
\copy t_base FROM 'seed/baseline/reported_baseline_2025.csv' WITH (FORMAT csv, HEADER true)
INSERT INTO kpi.reported_baseline SELECT * FROM t_base
ON CONFLICT (kpi_id, year) DO UPDATE SET reported_value = EXCLUDED.reported_value, note = EXCLUDED.note;

SELECT (SELECT count(*) FROM org.program) AS programs, (SELECT count(*) FROM org.project) AS projects,
       (SELECT count(*) FROM org.organisation) AS organisations, (SELECT count(*) FROM org.country) AS countries;

-- =============================================================================
-- 0003_pub.sql — Web of Science feed (register-feed door, KPIs 1–3)
--
-- Moved from research-outputs-poc/pub_schema.sql: record accessors, pub.record
-- with generated columns, pub.paper_author, pub.journal_metric,
-- pub.author_match, pub.review_queue, pub.answer_key. pub.norm/initials and
-- org.staff* moved to 0001. The KPI views (counted_paper, kpi_base, irs_fte,
-- kpi_values, data_status) are in 0008. Added: pub.pull_log (from the
-- walkthrough) and batch_id on pub.record. Idempotent.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS pub;

-- Record accessors (IMMUTABLE so they can back generated columns)
CREATE OR REPLACE FUNCTION pub.identifier(data jsonb, kind text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT i ->> 'value'
  FROM jsonb_array_elements(coalesce(data #> '{dynamic_data,cluster_related,identifiers,identifier}', '[]'::jsonb)) i
  WHERE i ->> 'type' = kind LIMIT 1
$$;
CREATE OR REPLACE FUNCTION pub.title_of(data jsonb, kind text)
RETURNS text LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT t ->> 'content'
  FROM jsonb_array_elements(coalesce(data #> '{static_data,summary,titles,title}', '[]'::jsonb)) t
  WHERE t ->> 'type' = kind LIMIT 1
$$;
CREATE OR REPLACE FUNCTION pub.editions(data jsonb)
RETURNS text[] LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
  SELECT coalesce(array_agg(e ->> 'value'), '{}')
  FROM jsonb_array_elements(coalesce(data #> '{static_data,summary,EWUID,edition}', '[]'::jsonb)) e
$$;

CREATE TABLE IF NOT EXISTS pub.record (
  wos_uid     text PRIMARY KEY,
  data        jsonb NOT NULL,
  fetched_at  timestamptz NOT NULL DEFAULT now(),
  -- generated from the record; the paths follow the Expanded API record shape
  doi         text   GENERATED ALWAYS AS (pub.identifier(data, 'doi')) STORED,
  issn        text   GENERATED ALWAYS AS (pub.identifier(data, 'issn')) STORED,
  eissn       text   GENERATED ALWAYS AS (pub.identifier(data, 'eissn')) STORED,
  pub_year    int    GENERATED ALWAYS AS ((data #>> '{static_data,summary,pub_info,pubyear}')::int) STORED,
  early_year  int    GENERATED ALWAYS AS ((data #>> '{static_data,summary,pub_info,early_access_year}')::int) STORED,
  journal     text   GENERATED ALWAYS AS (pub.title_of(data, 'source')) STORED,
  title       text   GENERATED ALWAYS AS (pub.title_of(data, 'item')) STORED,
  doc_type    text   GENERATED ALWAYS AS (data #>> '{static_data,summary,doctypes,doctype,0}') STORED,
  indices     text[] GENERATED ALWAYS AS (pub.editions(data)) STORED
);
CREATE INDEX IF NOT EXISTS record_year_idx ON pub.record (pub_year);

-- One row per author position. is_iita: the author's linked address carries
-- the institution's preferred (Organization-Enhanced) name.
CREATE OR REPLACE VIEW pub.paper_author AS
WITH n AS (
  SELECT r.wos_uid, r.pub_year,
         (a ->> 'seq_no')::int      AS seq,
         a ->> 'wos_standard'       AS wos_standard,
         a ->> 'full_name'          AS full_name,
         a ->> 'orcid_id'           AS orcid,
         a ->> 'r_id'               AS researcher_id,
         lower(a ->> 'email_addr')  AS email,
         a ->> 'addr_no'            AS addr_no,
         a ->> 'daisng_id'          AS wos_author_cluster
  FROM pub.record r,
       jsonb_array_elements(r.data #> '{static_data,summary,names,name}') a
  WHERE a ->> 'role' = 'author'
), addr AS (
  SELECT r.wos_uid,
         ad #>> '{address_spec,addr_no}'                          AS addr_no,
         ad #>> '{address_spec,full_address}'                     AS full_address,
         ad #>> '{address_spec,city}'                             AS city,
         ad #>> '{address_spec,country}'                          AS country,
         bool_or(o ->> 'pref' = 'Y' AND o ->> 'content' ILIKE '%International Institute of Tropical Agriculture%') AS is_iita
  FROM pub.record r,
       jsonb_array_elements(r.data #> '{static_data,fullrecord_metadata,addresses,address_name}') ad,
       jsonb_array_elements(ad #> '{address_spec,organizations,organization}') o
  GROUP BY 1, 2, 3, 4, 5
)
SELECT n.wos_uid, n.pub_year, n.seq, n.wos_standard, n.full_name,
       -- surname / initials as Web of Science writes them: "Surname, Given Names"
       pub.norm(split_part(coalesce(n.full_name, n.wos_standard), ',', 1))           AS surname_n,
       pub.norm(split_part(coalesce(n.full_name, n.wos_standard), ',', 2))           AS given_n,
       pub.initials(split_part(coalesce(n.full_name, n.wos_standard), ',', 2))       AS initials,
       n.orcid, n.researcher_id, n.email, n.wos_author_cluster,
       addr.full_address, addr.city, addr.country,
       coalesce(addr.is_iita, false) AS is_iita
FROM n
LEFT JOIN addr ON addr.wos_uid = n.wos_uid AND addr.addr_no = n.addr_no;

-- -----------------------------------------------------------------------------
-- Journal metrics (from Journal Citation Reports)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pub.journal_metric (
  issn      text NOT NULL,
  jcr_year  int  NOT NULL,
  journal   text,
  jif       numeric,
  quartile  text,
  category  text,
  PRIMARY KEY (issn, jcr_year)
);

-- (org.staff, org.staff_assignment, org.staff_alias: see 0001_org.sql)

-- -----------------------------------------------------------------------------
-- Matching results
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pub.author_match (
  wos_uid     text NOT NULL REFERENCES pub.record(wos_uid),
  seq         int  NOT NULL,
  staff_id    text NOT NULL REFERENCES org.staff(staff_id),
  method      text NOT NULL CHECK (method IN ('orcid','researcher_id','email','exact','alias','fuzzy','manual')),
  confidence  numeric NOT NULL,
  decided_by  text NOT NULL,                 -- 'match_authors.py' or a person
  decided_at  timestamptz NOT NULL DEFAULT now(),
  note        text,
  PRIMARY KEY (wos_uid, seq)
);
CREATE INDEX IF NOT EXISTS author_match_staff_idx ON pub.author_match (staff_id);

CREATE TABLE IF NOT EXISTS pub.review_queue (
  wos_uid     text NOT NULL REFERENCES pub.record(wos_uid),
  seq         int  NOT NULL,
  raw_name    text NOT NULL,
  affiliation text,
  candidates  jsonb NOT NULL,                -- [{staff_id, score, why}], best first
  reason      text NOT NULL,                 -- 'ambiguous' | 'low_score' | 'no_candidate'
  status      text NOT NULL DEFAULT 'open' CHECK (status IN ('open','matched','not_staff')),
  queued_at   timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (wos_uid, seq)
);

-- PoC only: what the generator knows. staff_id NULL = an IITA-affiliated
-- author who is not staff (student, visitor).
CREATE TABLE IF NOT EXISTS pub.answer_key (
  wos_uid  text NOT NULL,
  seq      int  NOT NULL,
  staff_id text,
  defect   text,                             -- how the name was written on the paper
  PRIMARY KEY (wos_uid, seq)
);

-- Batch envelope and pull log (deliverable-4 monitor reads both)
ALTER TABLE pub.record ADD COLUMN IF NOT EXISTS batch_id bigint REFERENCES stg.load_batch(batch_id);
CREATE INDEX IF NOT EXISTS record_batch_idx ON pub.record (batch_id);

CREATE TABLE IF NOT EXISTS pub.pull_log (
  pull_id      bigserial PRIMARY KEY,
  batch_id     bigint REFERENCES stg.load_batch(batch_id),
  query        text NOT NULL,             -- the WoS query string
  pulled_at    timestamptz NOT NULL DEFAULT now(),
  source_count int,                       -- QueryResult.RecordsFound
  fetched      int,
  note         text
);

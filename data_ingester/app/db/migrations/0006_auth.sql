-- =============================================================================
-- 0006_auth.sql — users, roles, and the visibility policy (deliverable 6 RBAC)
--
-- From access-control-poc: app_user, role_assignment, role_permission and
-- tools/policy.sql, which becomes auth.visible_projects(user_id) so the API
-- runs it once per request. The nine framework roles stay in the data; the
-- PoC demonstrates the contract's four (senior_management, program_leader,
-- project_data_officer as "project officer", mel_staff as "M&E/MELIA").
-- Idempotent.
-- =============================================================================
CREATE SCHEMA IF NOT EXISTS auth;

CREATE TABLE IF NOT EXISTS auth.app_user (
  user_id      text PRIMARY KEY,
  name         text NOT NULL,
  email        text NOT NULL UNIQUE,
  org_id       text NOT NULL REFERENCES org.organisation(org_id),
  active       boolean NOT NULL DEFAULT true,
  demonstrates text,                          -- demo-user note from the access-control PoC
  external_id  text                           -- Entra / Google subject, when federated
);

CREATE TABLE IF NOT EXISTS auth.role_assignment (
  assignment_id bigserial PRIMARY KEY,
  user_id    text NOT NULL REFERENCES auth.app_user(user_id),
  role       text NOT NULL CHECK (role IN (
               'senior_management','program_leader','project_leader','mel_staff',
               'data_manager','project_data_officer','researcher','partner','donor')),
  scope_type text CHECK (scope_type IN ('program','project','org')),
  scope_id   text,
  UNIQUE (user_id, role, scope_type, scope_id)
);

CREATE TABLE IF NOT EXISTS auth.role_permission (
  role      text NOT NULL,
  action    text NOT NULL,                     -- view | enter | edit | validate | approve | export | administer
  object    text NOT NULL,
  scope     text NOT NULL,                     -- all | own_program | own_project | own_org | published
  qualifier text,
  PRIMARY KEY (role, action, object)
);

-- The policy (tools/policy.sql) as a function: one row per project the caller
-- may see, fin = true where finance is visible too.
CREATE OR REPLACE FUNCTION auth.visible_projects(p_user_id text)
RETURNS TABLE (project_id text, fin boolean)
LANGUAGE sql STABLE AS $$
  SELECT p.project_id, bool_or(p.fin) AS fin
  FROM auth.app_user u
  JOIN auth.role_assignment r ON r.user_id = u.user_id
  JOIN (
    SELECT r.user_id, p.project_id, true AS fin
      FROM auth.role_assignment r, org.project p
     WHERE r.role = 'senior_management'
    UNION ALL
    SELECT r.user_id, p.project_id, true
      FROM auth.role_assignment r JOIN org.project p ON p.program_id = r.scope_id
     WHERE r.role = 'program_leader'
    UNION ALL
    SELECT r.user_id, p.project_id, true
      FROM auth.role_assignment r JOIN org.project p ON p.project_id = r.scope_id
     WHERE r.role = 'project_leader'
    UNION ALL
    SELECT r.user_id, p.project_id, true
      FROM auth.role_assignment r, org.project p
     WHERE r.role IN ('mel_staff', 'data_manager')
    UNION ALL
    SELECT r.user_id, p.project_id, true
      FROM auth.role_assignment r JOIN org.project p ON p.project_id = r.scope_id
     WHERE r.role = 'project_data_officer'
    UNION ALL
    SELECT r.user_id, p.project_id, false
      FROM auth.role_assignment r, org.project p
     WHERE r.role = 'researcher'
    UNION ALL
    SELECT r.user_id, pp.project_id, false
      FROM auth.role_assignment r JOIN org.project_partner pp ON pp.org_id = r.scope_id
     WHERE r.role = 'partner'
    UNION ALL
    SELECT r.user_id, g.project_id, g.financial_visibility
      FROM auth.role_assignment r JOIN org.grant_agreement g ON g.donor_org_id = r.scope_id
     WHERE r.role = 'donor'
  ) p ON p.user_id = r.user_id
  WHERE u.user_id = p_user_id AND u.active
  GROUP BY p.project_id
  ORDER BY p.project_id
$$;

-- Program-level finance is visible only when every project of the program is
CREATE OR REPLACE FUNCTION auth.visible_programs(p_user_id text)
RETURNS TABLE (program_id text, fin boolean)
LANGUAGE sql STABLE AS $$
  SELECT pj.program_id, bool_and(v.fin)
  FROM auth.visible_projects(p_user_id) v
  JOIN org.project pj USING (project_id)
  GROUP BY pj.program_id
$$;

-- Audit log (framework §18): before/after on mutations through the API
CREATE TABLE IF NOT EXISTS auth.audit_log (
  audit_id   bigserial PRIMARY KEY,
  user_id    text REFERENCES auth.app_user(user_id),
  at         timestamptz NOT NULL DEFAULT now(),
  action     text NOT NULL,
  table_name text NOT NULL,
  record_key text NOT NULL,
  before     jsonb,
  after      jsonb
);

-- Dev-only sign-in tokens for the demo users (no passwords in the PoC)
CREATE TABLE IF NOT EXISTS auth.dev_token (
  token      text PRIMARY KEY,
  user_id    text NOT NULL REFERENCES auth.app_user(user_id),
  expires_at timestamptz
);

-- 0010_api.sql — what the read API (api/, deliverable 6) needs from the policy
-- layer that 0006 does not already give it. Two additions, no new data:
--
--   auth.visible_projects_via   the same union as auth.visible_projects, keeping
--                               the ROLE that grants sight of each project. The
--                               OpenAPI contract's `access_via` field, and the
--                               join key for scoped permissions.
--   auth.covered_projects       the projects an (action, object) pair of the
--                               permission matrix covers for a caller. A project
--                               is covered iff a role that lets the caller see it
--                               also carries that permission row — which is what
--                               makes auth.role_permission.scope ('program',
--                               'funded_projects', …) come out right without
--                               restating any of it here.
--   auth.has_permission         the unscoped question ("may this caller export
--                               aggregates at all"), for endpoints with no project
--                               in the path.
--
-- auth.visible_projects is redefined as a wrapper so there stays exactly one copy
-- of the policy; tests/acceptance/test_d6_access.py still holds it to
-- me_platform/access/authorize.py. Idempotent; applied after 0009 by make migrate.

CREATE OR REPLACE FUNCTION auth.visible_projects_via(p_user_id text)
RETURNS TABLE(project_id text, role text, fin boolean)
LANGUAGE sql STABLE AS $function$
  SELECT p.project_id, p.role, p.fin
  FROM auth.app_user u
  JOIN (
    SELECT r.user_id, p.project_id, r.role, true AS fin
      FROM auth.role_assignment r, org.project p
     WHERE r.role = 'senior_management'
    UNION ALL
    SELECT r.user_id, p.project_id, r.role, true
      FROM auth.role_assignment r JOIN org.project p ON p.program_id = r.scope_id
     WHERE r.role = 'program_leader'
    UNION ALL
    SELECT r.user_id, p.project_id, r.role, true
      FROM auth.role_assignment r JOIN org.project p ON p.project_id = r.scope_id
     WHERE r.role = 'project_leader'
    UNION ALL
    SELECT r.user_id, p.project_id, r.role, true
      FROM auth.role_assignment r, org.project p
     WHERE r.role IN ('mel_staff', 'data_manager')
    UNION ALL
    SELECT r.user_id, p.project_id, r.role, true
      FROM auth.role_assignment r JOIN org.project p ON p.project_id = r.scope_id
     WHERE r.role = 'project_data_officer'
    UNION ALL
    SELECT r.user_id, p.project_id, r.role, false
      FROM auth.role_assignment r, org.project p
     WHERE r.role = 'researcher'
    UNION ALL
    SELECT r.user_id, pp.project_id, r.role, false
      FROM auth.role_assignment r JOIN org.project_partner pp ON pp.org_id = r.scope_id
     WHERE r.role = 'partner'
    UNION ALL
    SELECT r.user_id, g.project_id, r.role, g.financial_visibility
      FROM auth.role_assignment r JOIN org.grant_agreement g ON g.donor_org_id = r.scope_id
     WHERE r.role = 'donor'
  ) p ON p.user_id = u.user_id
  WHERE u.user_id = p_user_id AND u.active
  ORDER BY p.project_id, p.role
$function$;

CREATE OR REPLACE FUNCTION auth.visible_projects(p_user_id text)
RETURNS TABLE(project_id text, fin boolean)
LANGUAGE sql STABLE AS $function$
  SELECT v.project_id, bool_or(v.fin) AS fin
  FROM auth.visible_projects_via(p_user_id) v
  GROUP BY v.project_id
  ORDER BY v.project_id
$function$;

CREATE OR REPLACE FUNCTION auth.covered_projects(p_user_id text, p_action text, p_object text)
RETURNS TABLE(project_id text, fin boolean)
LANGUAGE sql STABLE AS $function$
  SELECT v.project_id, bool_or(v.fin) AS fin
  FROM auth.visible_projects_via(p_user_id) v
  JOIN auth.role_permission rp
    ON rp.role = v.role AND rp.action = p_action AND rp.object = p_object
  GROUP BY v.project_id
  ORDER BY v.project_id
$function$;

CREATE OR REPLACE FUNCTION auth.has_permission(p_user_id text, p_action text, p_object text)
RETURNS boolean
LANGUAGE sql STABLE AS $function$
  SELECT EXISTS (
    SELECT 1
    FROM auth.app_user u
    JOIN auth.role_assignment r ON r.user_id = u.user_id
    JOIN auth.role_permission rp ON rp.role = r.role
    WHERE u.user_id = p_user_id AND u.active
      AND rp.action = p_action AND rp.object = p_object
  )
$function$;

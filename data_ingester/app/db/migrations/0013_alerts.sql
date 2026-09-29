-- =============================================================================
-- 0013_alerts.sql — who resolved an alert, and why
--
-- kpi.alert (0005) has raised_at and resolved_at, which is enough to hide a
-- resolved alert and not enough to answer "who decided this was fine, and on
-- what grounds". The resolve action is the one write the PoC API performs, so
-- the row it writes has to be auditable: a timestamp with no author is not.
--
-- Rule 4 in the same spirit as a finding: resolving an alert never deletes it.
-- The row stays, gains three fields, and drops out of the open list.
-- =============================================================================
ALTER TABLE kpi.alert ADD COLUMN IF NOT EXISTS resolved_by text REFERENCES auth.app_user(user_id);
ALTER TABLE kpi.alert ADD COLUMN IF NOT EXISTS resolution_note text;

-- An alert already resolved cannot be resolved again into a different story:
-- resolved_at and resolved_by travel together or not at all.
ALTER TABLE kpi.alert DROP CONSTRAINT IF EXISTS alert_resolution_is_whole;
ALTER TABLE kpi.alert ADD CONSTRAINT alert_resolution_is_whole
  CHECK ((resolved_at IS NULL) = (resolved_by IS NULL) OR resolved_by IS NULL);

CREATE INDEX IF NOT EXISTS alert_open_idx ON kpi.alert (rule_id, raised_at DESC)
  WHERE resolved_at IS NULL;
CREATE INDEX IF NOT EXISTS alert_project_idx ON kpi.alert (project_id) WHERE project_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS alert_program_idx ON kpi.alert (program_id) WHERE program_id IS NOT NULL;

-- The alert list as the panel reads it: the rule's own description beside the
-- instance's message, so a row says both what tripped and what the rule is.
-- The scope columns stay as they are; the API filters them against the caller's
-- covered projects, because the policy lives in auth.* and not in a view.
CREATE OR REPLACE VIEW kpi.v_alert AS
SELECT a.alert_id, a.rule_id, r.description AS rule_description, r.params AS rule_params,
       a.calc_run_id, a.kpi_id, k.kpi_name, a.program_id, a.project_id, a.period_id,
       a.severity, a.message, a.raised_at, a.resolved_at, a.resolved_by, a.resolution_note,
       CASE WHEN a.resolved_at IS NULL THEN 'open' ELSE 'resolved' END AS state,
       CASE WHEN a.project_id IS NOT NULL THEN 'project'
            WHEN a.program_id IS NOT NULL THEN 'program'
            ELSE 'institution' END AS level
FROM kpi.alert a
JOIN kpi.alert_rule r USING (rule_id)
LEFT JOIN org.kpi k ON k.kpi_id = a.kpi_id;

COMMENT ON VIEW kpi.v_alert IS
  'kpi.alert with its rule and KPI names, and the level its scope columns imply. Unscoped: the API applies auth.covered_projects.';

-- -----------------------------------------------------------------------------
-- One open alert per situation.
--
-- kpi.alert had no uniqueness, so every engine run re-raised every alert that
-- was still true: five runs of the demo chain left 330 open alerts describing
-- 66 situations. A panel built on that would tell a programme leader the same
-- thing five times and make the count meaningless, and a resolve action would
-- resolve one copy of five.
--
-- Rule 4 is not in play here. It governs staging rows and findings — the record
-- of what arrived and what a check said about it. An alert is engine output,
-- recomputed by every calc run from kpi.program_result, so collapsing the
-- copies loses nothing that a run cannot rebuild.
--
-- NULLS NOT DISTINCT because the scope columns are meant to be compared as the
-- situation they describe: two institution-level alerts (program_id NULL) about
-- the same KPI and period are the same alert, not two.
WITH ranked AS (
  SELECT alert_id,
         row_number() OVER (PARTITION BY rule_id, kpi_id, program_id, project_id, period_id
                            ORDER BY raised_at, alert_id) AS n
  FROM kpi.alert WHERE resolved_at IS NULL
)
DELETE FROM kpi.alert WHERE alert_id IN (SELECT alert_id FROM ranked WHERE n > 1);

CREATE UNIQUE INDEX IF NOT EXISTS alert_one_open_per_situation
  ON kpi.alert (rule_id, kpi_id, program_id, project_id, period_id) NULLS NOT DISTINCT
  WHERE resolved_at IS NULL;

-- The performance rule's description said "prorated target". Nothing is
-- prorated: org.kpi_target is annual, the rule reads kpi.program_result, and
-- kpi.program_result carries annual rows only (engine/run.py). 0005 now seeds
-- the corrected text; this carries it to databases seeded before, and leaves a
-- description MELIA has since rewritten alone.
UPDATE kpi.alert_rule
SET description = 'KPI figure below the threshold share of its annual target'
WHERE rule_id = 'performance' AND description = 'KPI achievement below threshold of prorated target';

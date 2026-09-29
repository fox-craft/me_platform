-- =============================================================================
-- 0014_budget.sql — budget utilisation, from the period snapshot
--
-- kpi.period_snapshot (0005) pairs an outcome with the money that bought it,
-- append-only, so the pair is what it was on the day it was taken. Nothing read
-- it until now. These two views are what the budget-utilisation card reads.
--
-- Two rules shape them:
--
--  * The newest snapshot wins. Taking a snapshot twice is two points in a
--    history, not a duplicate, so every read is DISTINCT ON … ORDER BY
--    created_at DESC. A consumer that assumed one row per period would start
--    showing an older figure the second time anyone ran `make snapshot`.
--
--  * Utilisation is recomputed from money, never averaged from percentages
--    (rule 3). A programme's utilisation is Σ spend / Σ budget across its
--    projects — the average of four project percentages is a number that
--    describes nothing, and it is wrong whenever the projects differ in size.
--
-- Finance is annual: org.project_finance is keyed on a year, so a quarterly
-- snapshot carries an outcome and no budget. Those rows are left with NULL
-- money rather than a quarter of the annual budget, because IITA does not
-- budget by quarter and inventing a quarterly figure would put a number on the
-- screen that no one at DRMU could reconcile.
-- =============================================================================

-- One row per project and period: the newest snapshot's money, and the outcome
-- that came with it. kpi_id is carried because cost-per-outcome is per
-- indicator; the money repeats across a project's indicators, which is why the
-- programme roll-up below deduplicates on (project, period) before summing.
CREATE OR REPLACE VIEW kpi.v_budget_utilisation AS
SELECT DISTINCT ON (s.project_id, s.period_id, s.kpi_id)
       s.snapshot_id, s.kpi_id, s.program_id, s.project_id, s.period_id,
       s.outcome_actual, s.outcome_target, s.outcome_unit,
       s.budget_allocated, s.spend_actual, s.currency,
       CASE WHEN s.budget_allocated > 0
            THEN round(100.0 * s.spend_actual / s.budget_allocated, 1) END AS utilisation_pct,
       s.spend_actual > s.budget_allocated AS overspent,
       s.cost_per_outcome_actual, s.cost_per_outcome_planned,
       s.created_at AS taken_at
FROM kpi.period_snapshot s
ORDER BY s.project_id, s.period_id, s.kpi_id, s.created_at DESC, s.snapshot_id DESC;

-- The programme card. The money is summed over the programme's projects once —
-- hence the DISTINCT ON (project, period) inner step, so a project with twelve
-- indicators does not contribute its budget twelve times — and the percentage
-- comes out of the two sums.
CREATE OR REPLACE VIEW kpi.v_program_budget AS
WITH per_project AS (
  SELECT DISTINCT ON (project_id, period_id)
         program_id, project_id, period_id, budget_allocated, spend_actual, currency, taken_at
  FROM kpi.v_budget_utilisation
  ORDER BY project_id, period_id, taken_at DESC
)
SELECT program_id, period_id,
       count(*)                                        AS projects,
       count(*) FILTER (WHERE spend_actual > budget_allocated) AS projects_overspent,
       sum(budget_allocated)                           AS budget_allocated,
       sum(spend_actual)                               AS spend_actual,
       max(currency)                                   AS currency,
       CASE WHEN sum(budget_allocated) > 0
            THEN round(100.0 * sum(spend_actual) / sum(budget_allocated), 1) END AS utilisation_pct,
       sum(spend_actual) > sum(budget_allocated)       AS overspent,
       max(taken_at)                                   AS taken_at
FROM per_project
WHERE program_id IS NOT NULL AND budget_allocated IS NOT NULL
GROUP BY program_id, period_id;

COMMENT ON VIEW kpi.v_budget_utilisation IS
  'Newest kpi.period_snapshot per (project, period, KPI), with utilisation and the overspend flag. Annual periods only carry money; org.project_finance has no quarterly grain.';
COMMENT ON VIEW kpi.v_program_budget IS
  'Programme budget utilisation: Σ spend / Σ budget over the programme''s projects, never the average of their percentages (rule 3).';

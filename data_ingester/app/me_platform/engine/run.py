"""
engine/run.py — the M&E engine run (deliverable 5).

What a run does, in order:
  1. opens kpi.calc_run
  2. LIVE basis: materialises every row of ssv.kpi_dashboard (the survey,
     publication and feed views, each KPI served by the door org.kpi.source
     names) into kpi.kpi_value(basis='live')
  3. APPROVED basis: the same rows, restricted to (program, period) pairs
     with kpi.period_approval.status = 'approved' — the figure external roles
     see (see "Roles on a Computed System")
  4. QUARTERLY: the same two bases at quarterly grain, recomputed from the
     record spine (ssv.kpi_period_values, migration 0011) rather than split out
     of the annual figure — four quarters of a count_distinct KPI do not sum to
     its year, and rule 3 forbids making them
  5. records program/institution rows in kpi.program_result with target,
     achievement and traffic-light status (framework §14.2 defaults)
  6. builds the per-record drill-down for the count-type KPIs
     (engine/contributions.py → kpi.project_contribution /
     kpi.contribution_record); the views remain the reference implementation
     the contributions reconcile to
  7. evaluates the alert rules (engine/alerts.py)
  8. closes the run

    python -m me_platform.engine.run [--period 2026|2026-Q3] [--by system|user]
"""
from __future__ import annotations

import argparse
import json

from me_platform import db
from me_platform.engine import alerts, contributions

LIVE_SQL = """
INSERT INTO kpi.kpi_value (basis, kpi_id, level, entity_id, period, value, numerator, denominator, calc_run_id)
SELECT 'live', kpi_id, level, coalesce(project_id, program_id, '*'), year::text, value, numerator, denominator, %(run)s
FROM ssv.kpi_dashboard
WHERE value IS NOT NULL AND (%(period)s::text IS NULL OR year::text = %(period)s::text)
ON CONFLICT (basis, kpi_id, level, entity_id, period) DO UPDATE
  SET value = EXCLUDED.value, numerator = EXCLUDED.numerator, denominator = EXCLUDED.denominator,
      calc_run_id = EXCLUDED.calc_run_id
"""

APPROVED_SQL = """
INSERT INTO kpi.kpi_value (basis, kpi_id, level, entity_id, period, value, numerator, denominator, calc_run_id)
SELECT 'approved', d.kpi_id, d.level, coalesce(d.project_id, d.program_id, '*'), d.year::text, d.value, d.numerator, d.denominator, %(run)s
FROM ssv.kpi_dashboard d
WHERE d.value IS NOT NULL AND (%(period)s::text IS NULL OR d.year::text = %(period)s::text)
  AND (
    (d.level IN ('program','project') AND EXISTS (
        SELECT 1 FROM kpi.period_approval a WHERE a.program_id = d.program_id AND a.period = d.year::text AND a.status = 'approved'))
    OR (d.level = 'institution' AND NOT EXISTS (      -- institution figure is approved when every contributing program is
        SELECT 1 FROM ssv.kpi_dashboard p
        WHERE p.kpi_id = d.kpi_id AND p.level = 'program' AND p.year = d.year
          AND NOT EXISTS (SELECT 1 FROM kpi.period_approval a
                          WHERE a.program_id = p.program_id AND a.period = p.year::text AND a.status = 'approved')))
  )
ON CONFLICT (basis, kpi_id, level, entity_id, period) DO UPDATE
  SET value = EXCLUDED.value, numerator = EXCLUDED.numerator, denominator = EXCLUDED.denominator,
      calc_run_id = EXCLUDED.calc_run_id
"""

# The quarterly bases. Same two rules as the annual ones — live is every row,
# approved is the rows whose (program, period) is approved — over the period
# view instead of the annual dashboard. The approval grain is the period itself,
# so approving 2025 does not approve 2025-Q3 and vice versa: kpi.period_approval
# is keyed on the period text, and a quarter is a different period.
QUARTERLY_LIVE_SQL = """
INSERT INTO kpi.kpi_value (basis, kpi_id, level, entity_id, period, value, numerator, denominator, calc_run_id)
SELECT 'live', kpi_id, level, coalesce(project_id, program_id, '*'), period_id, value, numerator, denominator, %(run)s
FROM ssv.kpi_quarterly
WHERE value IS NOT NULL AND (%(quarters)s::text IS NULL OR period_id LIKE %(quarters)s)
ON CONFLICT (basis, kpi_id, level, entity_id, period) DO UPDATE
  SET value = EXCLUDED.value, numerator = EXCLUDED.numerator, denominator = EXCLUDED.denominator,
      calc_run_id = EXCLUDED.calc_run_id
"""

QUARTERLY_APPROVED_SQL = """
INSERT INTO kpi.kpi_value (basis, kpi_id, level, entity_id, period, value, numerator, denominator, calc_run_id)
SELECT 'approved', q.kpi_id, q.level, coalesce(q.project_id, q.program_id, '*'), q.period_id,
       q.value, q.numerator, q.denominator, %(run)s
FROM ssv.kpi_quarterly q
WHERE q.value IS NOT NULL AND (%(quarters)s::text IS NULL OR q.period_id LIKE %(quarters)s)
  AND (
    (q.level IN ('program','project') AND EXISTS (
        SELECT 1 FROM kpi.period_approval a
        WHERE a.program_id = q.program_id AND a.period = q.period_id AND a.status = 'approved'))
    OR (q.level = 'institution' AND NOT EXISTS (
        SELECT 1 FROM ssv.kpi_quarterly p
        WHERE p.kpi_id = q.kpi_id AND p.level = 'program' AND p.period_id = q.period_id
          AND NOT EXISTS (SELECT 1 FROM kpi.period_approval a
                          WHERE a.program_id = p.program_id AND a.period = p.period_id AND a.status = 'approved')))
  )
ON CONFLICT (basis, kpi_id, level, entity_id, period) DO UPDATE
  SET value = EXCLUDED.value, numerator = EXCLUDED.numerator, denominator = EXCLUDED.denominator,
      calc_run_id = EXCLUDED.calc_run_id
"""

RESULT_SQL = """
INSERT INTO kpi.program_result (calc_run_id, kpi_id, program_id, period_id, value, value_live, numerator, denominator,
                                target, achievement_pct, performance_status, data_quality_status, approval_status)
SELECT %(run)s, l.kpi_id, nullif(l.entity_id, '*'), l.period,
       a.value, l.value, l.numerator, l.denominator, t.target,
       CASE WHEN t.target > 0 THEN round(100.0 * l.value / t.target, 1) END,
       CASE WHEN t.target IS NULL THEN 'no_target'
            WHEN l.value >= 0.9 * t.target THEN 'on_track'
            WHEN l.value >= 0.7 * t.target THEN 'attention_required'
            ELSE 'off_track' END,
       CASE WHEN EXISTS (SELECT 1 FROM kpi.finding f WHERE f.disposition IN ('open','under_review')
                           AND (f.program_id = nullif(l.entity_id, '*') OR l.entity_id = '*')) THEN 'flagged' ELSE 'clean' END,
       CASE WHEN a.value IS NOT NULL THEN 'approved' ELSE 'draft' END
FROM kpi.kpi_value l
LEFT JOIN kpi.kpi_value a ON a.basis = 'approved' AND a.kpi_id = l.kpi_id AND a.level = l.level
                          AND a.entity_id = l.entity_id AND a.period = l.period
LEFT JOIN org.kpi_target t ON t.kpi_id = l.kpi_id AND t.level = l.level AND t.entity_id = l.entity_id
                          AND t.year::text = l.period
WHERE l.basis = 'live' AND l.level IN ('program','institution') AND l.calc_run_id = %(run)s
  AND l.period NOT LIKE '%%-Q%%'    -- annual only: org.kpi_target is annual, and a
ON CONFLICT DO NOTHING              -- prorated quarterly target is a figure nobody reported
"""


def grains(period: str | None) -> tuple[str | None, str | None, bool]:
    """Split one --period argument into the two grains it selects.

    A year selects the year and its four quarters, because "run 2026" means the
    whole of 2026 and the quarters are part of it. A quarter selects itself
    alone and no annual row: recomputing the year from a quarterly argument
    would rewrite the annual figure from one quarter's records.

    Returns (annual period, quarterly LIKE pattern, period is a quarter).
    """
    if period is None:
        return None, None, False
    if "-Q" in period:
        return None, period, True
    return period, period + "-Q%", False


def run(period: str | None = None, triggered_by: str = "system") -> int:
    annual, quarters, quarter_only = grains(period)
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO kpi.calc_run (triggered_by, notes) VALUES (%s, %s) RETURNING calc_run_id",
                    (triggered_by, json.dumps({"period": period})))
        run_id = cur.fetchone()[0]
        params = {"run": run_id, "period": annual, "quarters": quarters}
        n_live = n_appr = 0
        if not quarter_only:
            cur.execute(LIVE_SQL, params); n_live = cur.rowcount
            cur.execute(APPROVED_SQL, params); n_appr = cur.rowcount
        cur.execute(QUARTERLY_LIVE_SQL, params); n_qlive = cur.rowcount
        cur.execute(QUARTERLY_APPROVED_SQL, params); n_qappr = cur.rowcount
        cur.execute(RESULT_SQL, params); n_res = cur.rowcount
        n_alerts = alerts.evaluate(cur, run_id, annual)
        conn.commit()          # contributions.build() opens its own connection
    n_contrib = sum(contributions.build(run_id, annual).values())
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("UPDATE kpi.calc_run SET finished_at = now(), status = 'succeeded', notes = notes || %s WHERE calc_run_id = %s",
                    (json.dumps({"live": n_live, "approved": n_appr,
                                 "quarterly_live": n_qlive, "quarterly_approved": n_qappr,
                                 "results": n_res, "contributions": n_contrib,
                                 "alerts": n_alerts}), run_id))
        conn.commit()
    print(f"calc_run {run_id}: live={n_live} approved={n_appr} "
          f"quarterly={n_qlive}/{n_qappr} results={n_res} "
          f"contributions={n_contrib} alerts={n_alerts}")
    return run_id


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", help="a year (2026, with its quarters) or one quarter (2026-Q3); default all")
    ap.add_argument("--by", default="system")
    a = ap.parse_args()
    run(a.period, a.by)


if __name__ == "__main__":
    main()

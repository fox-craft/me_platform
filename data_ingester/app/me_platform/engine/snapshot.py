"""
engine/snapshot.py — kpi.period_snapshot: one row per KPI × entity × period
pairing the outcome (from kpi.kpi_value, live basis) with the finance figures
(org.project_finance) so the budget-utilisation and cost-per-outcome cards
have a history that is never overwritten. Inserts new rows; never updates.

Append-only is the point: a snapshot is what the figures were on the day it was
taken, and taking one twice is two points in a history rather than a mistake.
The consumers therefore read the newest row per (KPI, project, period) — see
kpi.v_budget_utilisation, migration 0014 — and never assume one row exists.

    python -m me_platform.engine.snapshot --period 2026
    python -m me_platform.engine.snapshot            # every period the engine has
"""
from __future__ import annotations

import argparse

from me_platform import db

SQL = """
INSERT INTO kpi.period_snapshot (kpi_id, program_id, project_id, period_id, outcome_actual, outcome_target, outcome_unit,
                                 outcome_as_of, spend_actual, budget_allocated, finance_as_of)
SELECT v.kpi_id, p.program_id, p.project_id, %(period)s,
       v.value, t.target, k.unit, now(),
       f.expenditure_usd, f.budget_usd, now()
FROM kpi.kpi_value v
JOIN org.project p ON v.level = 'project' AND v.entity_id = p.project_id
JOIN org.kpi k USING (kpi_id)
LEFT JOIN org.kpi_target t ON t.kpi_id = v.kpi_id AND t.level = 'project' AND t.entity_id = p.project_id AND t.year::text = %(period)s
LEFT JOIN org.project_finance f ON f.project_id = p.project_id AND f.year::text = %(period)s
WHERE v.basis = 'live' AND v.period = %(period)s
"""


PERIODS_SQL = """
SELECT DISTINCT period FROM kpi.kpi_value
WHERE basis = 'live' AND level = 'project' ORDER BY period
"""


def snapshot(period: str | None = None) -> int:
    """Snapshot one period, or every period the engine has figures for."""
    with db.connect() as conn, conn.cursor() as cur:
        if period is None:
            cur.execute(PERIODS_SQL)
            periods = [row[0] for row in cur.fetchall()]
        else:
            periods = [period]
        total = 0
        for one in periods:
            cur.execute(SQL, {"period": one})
            print(f"snapshot {one}: {cur.rowcount} rows")
            total += cur.rowcount
        conn.commit()
    return total


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", help="one period; default every period the engine has figures for")
    snapshot(ap.parse_args().period)

"""
engine/alerts.py — the three configurable alert rules (deliverable 6):
underperforming indicators, delayed submissions, open data-quality findings.
Thresholds live in kpi.alert_rule.params so MELIA can tune them without code.

Every rule inserts against the partial unique index
`alert_one_open_per_situation` (migration 0013) and lets a conflict pass: a
situation that is still true at the next run keeps the alert it already has,
with its original raised_at, so "open since" means something and resolving it
resolves one row rather than one of five. An alert that was resolved and then
goes wrong again is raised afresh, because the index covers only the open ones.
"""
from __future__ import annotations

import json


def _params(cur, rule_id):
    cur.execute("SELECT enabled, params FROM kpi.alert_rule WHERE rule_id = %s", (rule_id,))
    r = cur.fetchone()
    if not r or not r[0]:
        return None
    return r[1] if isinstance(r[1], dict) else json.loads(r[1])


def evaluate(cur, run_id: int, period: str | None) -> int:
    n = 0
    # 1. performance: below threshold % of target (program and institution rows of this run)
    #    A share of fewer than ssv.min_group_size() people is withheld on every
    #    screen, status included (the status is derived from the value), so it
    #    raises no alert: an alert naming it would publish both.
    p = _params(cur, "performance")
    if p:
        cur.execute("""
            INSERT INTO kpi.alert (rule_id, calc_run_id, kpi_id, program_id, period_id, severity, message)
            SELECT 'performance', %s, r.kpi_id, r.program_id, r.period_id,
                   CASE WHEN r.achievement_pct < %s / 2.0 THEN 'critical' ELSE 'warning' END,
                   format('%%s at %%s%%%% of target (%%s of %%s)', r.kpi_id, r.achievement_pct, r.value_live, r.target)
            FROM kpi.program_result r
            JOIN org.kpi k ON k.kpi_id = r.kpi_id
            WHERE r.calc_run_id = %s AND r.target IS NOT NULL AND r.achievement_pct < %s
              AND NOT (k.counts_people AND r.denominator IS NOT NULL
                       AND r.denominator < ssv.min_group_size())
            ON CONFLICT DO NOTHING""",
            (run_id, p["threshold_pct"], run_id, p["threshold_pct"]))
        n += cur.rowcount
    # 2. delayed submission: active projects with no survey/register record in the period
    p = _params(cur, "delayed_submission")
    if p and period:
        cur.execute("""
            INSERT INTO kpi.alert (rule_id, calc_run_id, program_id, project_id, period_id, severity, message)
            SELECT 'delayed_submission', %(run)s, pj.program_id, pj.project_id, %(p)s::text, 'warning',
                   format('no submissions or register records from %%s in %%s', pj.project_id, %(p)s::text)
            FROM org.project pj
            WHERE pj.status = 'active' AND %(p)s::int BETWEEN pj.start_year AND pj.end_year
              AND NOT EXISTS (SELECT 1 FROM kobo.submission s JOIN kobo.asset a USING (asset_uid)
                              WHERE a.project_id = pj.project_id AND extract(year FROM s.submitted_at)::text = %(p)s::text)
              AND NOT EXISTS (SELECT 1 FROM feed.training_attendance f WHERE f.project_id = pj.project_id AND extract(year FROM f.course_date)::text = %(p)s::text)
              AND NOT EXISTS (SELECT 1 FROM feed.engagement f WHERE f.project_id = pj.project_id AND extract(year FROM f.occurred_on)::text = %(p)s::text)
              AND NOT EXISTS (SELECT 1 FROM feed.proposal f WHERE f.project_id = pj.project_id AND extract(year FROM f.submitted_on)::text = %(p)s::text)
            ON CONFLICT DO NOTHING""",
            {"run": run_id, "p": period})
        n += cur.rowcount
    # 3. open findings older than max_age_days
    p = _params(cur, "open_flags")
    if p:
        cur.execute("""
            INSERT INTO kpi.alert (rule_id, calc_run_id, program_id, project_id, severity, message)
            SELECT 'open_flags', %(run)s, program_id, project_id, 'warning',
                   format('%%s data-quality finding(s) open for more than %%s days', count(*), %(d)s::int)
            FROM kpi.finding
            WHERE disposition IN ('open','under_review') AND raised_at < now() - (%(d)s::int || ' days')::interval
            GROUP BY program_id, project_id
            ON CONFLICT DO NOTHING""",
            {"run": run_id, "d": p["max_age_days"]})
        n += cur.rowcount
    return n

"""
engine/contributions.py — per-record drill-down for the count-type KPIs
(deliverable 5, framework §5.3).

The live views (0007–0009) are the reference implementation: one number per
KPI / level / year. They cannot answer "which records made that number, and
what happened to the ones that did not", which is what M&E sign-off and the
KPI-detail screen need. This builds that layer:

  kpi.project_contribution   one row per (project, KPI, period) — the project's
                             contribution to the institution figure, with the
                             raw / flagged / duplicate arithmetic beside it
  kpi.contribution_record    every source record that was CONSIDERED, with
                             included = true|false and, when false, why

Three KPIs, one per door, so each source family is covered:

  KPI 6   survey      kobo.submission        entity rsp_key     count_distinct
  KPI 8   feed        feed.variety_release   entity variety_id  sum(distinct)
  KPI 18  feed        feed.proposal          entity proposal id percentage

Disposition of a record — exactly one of three, so the arithmetic closes:

  1. DUPLICATE. Deduplication is global per (KPI, period), because that is the
     grain the catalogue documents ("deduplicated by variety_id across
     programs", "dedup on rsp_key") and framework §6.2 forbids summing
     distinct counts. Each entity keeps ONE record — an unflagged one if it
     has one, else the lowest source_record_id — and the rest are
     `duplicate_of:<kept source_record_id>`.
  2. FLAGGED. The keeper is excluded when kpi.finding holds an open or
     under-review finding against its (source_table, source_record_id):
     `flagged:<check>`. Flag, never delete (rule 4) — the row stays in
     kpi.contribution_record with its reason, which is what the drill-down
     shows.
  3. INCLUDED.

  raw rows = record_count + excluded_flagged + excluded_duplicate

Duplicate is decided BEFORE flagged, so a re-report of an already-counted
entity reads as the duplicate it is rather than as whichever quality rule also
noticed it.

What reconciles with what (tests/acceptance/test_d5_engine.py):

  * flag-blind, over ALL considered records  = the institution view value
    (the views do not know about kpi.finding — deliberately; they are the
    raw basis and the engine is the flag-aware one)
  * flag-aware, over INCLUDED records        = Σ contributions
  * per contribution                         = raw − flagged − duplicates

Because dedup is global, a project's contribution is NOT its project-level
view value when an entity it reported was already counted elsewhere. That is
the point of the table: the contributions sum to the institution figure.

    python -m me_platform.engine.contributions [--period 2026] [--run <calc_run_id>]
"""
from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP

from me_platform import db

# -----------------------------------------------------------------------------
# One spec per KPI. records_sql returns the record family at its finest grain:
#   (project_id, period_id, source_record_id, entity_id, in_numerator)
# in_numerator drives the percentage family; for the count family it is true.
# -----------------------------------------------------------------------------
SPECS: dict[str, dict[str, str]] = {
    "KPI 6": {
        "result_type": "kobo_submission",
        "source_table": "kobo.submission",
        "kind": "count",
        "records_sql": """
            SELECT b.project_id, b.year::text, b.asset_uid || ':' || b.sub_id, b.rsp_key, true
            FROM ssv.kpi_survey_base b
            WHERE b.registered AND b.project_id IS NOT NULL AND b.rsp_key IS NOT NULL
              AND (%(period)s::text IS NULL OR b.year::text = %(period)s::text)""",
    },
    "KPI 8": {
        "result_type": "variety_release",
        "source_table": "feed.variety_release",
        "kind": "count",
        "records_sql": """
            SELECT v.project_id, extract(year FROM v.released_on)::int::text, v.source_record_id, v.variety_id, true
            FROM feed.variety_release v
            WHERE v.project_id IS NOT NULL
              AND (%(period)s::text IS NULL OR extract(year FROM v.released_on)::int::text = %(period)s::text)""",
    },
    "KPI 18": {
        "result_type": "proposal",
        "source_table": "feed.proposal",
        "kind": "percentage",
        "records_sql": """
            SELECT p.project_id, extract(year FROM coalesce(p.decided_on, p.submitted_on))::int::text,
                   p.source_record_id, p.source_record_id, p.has_gysi
            FROM feed.proposal p
            WHERE p.status = 'approved' AND p.project_id IS NOT NULL
              AND (%(period)s::text IS NULL OR
                   extract(year FROM coalesce(p.decided_on, p.submitted_on))::int::text = %(period)s::text)""",
    },
}

FLAGS_SQL = """
SELECT source_table, source_record_id, min("check")
FROM kpi.finding
WHERE disposition IN ('open','under_review') AND source_table IS NOT NULL AND source_record_id IS NOT NULL
GROUP BY 1, 2
"""

CONTRIB_SQL = """
INSERT INTO kpi.project_contribution
  (calc_run_id, project_id, kpi_id, period_id, value, numerator, denominator,
   record_count, excluded_flagged, excluded_duplicate)
VALUES (%(run)s, %(project)s, %(kpi)s, %(period)s, %(value)s, %(numerator)s, %(denominator)s,
        %(record_count)s, %(flagged)s, %(duplicate)s)
ON CONFLICT (calc_run_id, project_id, kpi_id, period_id) DO UPDATE
  SET value = EXCLUDED.value, numerator = EXCLUDED.numerator, denominator = EXCLUDED.denominator,
      record_count = EXCLUDED.record_count, excluded_flagged = EXCLUDED.excluded_flagged,
      excluded_duplicate = EXCLUDED.excluded_duplicate
RETURNING contribution_id
"""

RECORD_SQL = """
INSERT INTO kpi.contribution_record
  (contribution_id, result_type, source_table, source_record_id, entity_id, included, exclusion_reason)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (contribution_id, source_table, source_record_id) DO UPDATE
  SET entity_id = EXCLUDED.entity_id, included = EXCLUDED.included,
      exclusion_reason = EXCLUDED.exclusion_reason
"""


def pct(numerator: int, denominator: int) -> Decimal | None:
    """The percentage family, rounded as the views round it (1 decimal)."""
    if not denominator:
        return None
    return (Decimal(100) * numerator / denominator).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def disposition(records: list[dict], flagged: dict[tuple[str, str], str], source_table: str) -> None:
    """Assign each record exactly one of included / duplicate_of / flagged.

    Deduplication is global per period (the caller passes one period's records):
    each entity keeps one record, preferring an unflagged one, then the lowest
    source_record_id. Mutates the records in place.
    """
    def is_flagged(r: dict) -> bool:
        return (source_table, r["source_record_id"]) in flagged

    by_entity: dict[str, list[dict]] = {}
    for r in records:
        by_entity.setdefault(r["entity_id"], []).append(r)

    for group in by_entity.values():
        keeper = min(group, key=lambda r: (is_flagged(r), r["source_record_id"]))
        for r in group:
            if r is not keeper:
                r["included"] = False
                r["exclusion_reason"] = f"duplicate_of:{keeper['source_record_id']}"
            elif is_flagged(r):
                r["included"] = False
                r["exclusion_reason"] = "flagged:" + flagged[(source_table, r["source_record_id"])]
            else:
                r["included"] = True
                r["exclusion_reason"] = None


def build(run_id: int, period: str | None = None) -> dict[str, int]:
    """Build contributions and their drill-down for every KPI in SPECS."""
    out: dict[str, int] = {}
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute(FLAGS_SQL)
        flagged = {(t, rid): check for t, rid, check in cur.fetchall()}

        for kpi_id, spec in SPECS.items():
            cur.execute(spec["records_sql"], {"period": period})
            records = [{"project_id": pj, "period_id": per, "source_record_id": rid,
                        "entity_id": ent, "in_numerator": bool(num)}
                       for pj, per, rid, ent, num in cur.fetchall()]

            by_period: dict[str, list[dict]] = {}
            for r in records:
                by_period.setdefault(r["period_id"], []).append(r)
            for group in by_period.values():
                disposition(group, flagged, spec["source_table"])

            # one contribution per (project, period), holding its own records
            buckets: dict[tuple[str, str], list[dict]] = {}
            for r in records:
                buckets.setdefault((r["project_id"], r["period_id"]), []).append(r)

            n = 0
            for (project_id, period_id), rows in sorted(buckets.items()):
                included = [r for r in rows if r["included"]]
                dup = sum(1 for r in rows if not r["included"] and r["exclusion_reason"].startswith("duplicate_of:"))
                flg = sum(1 for r in rows if not r["included"] and r["exclusion_reason"].startswith("flagged:"))
                if spec["kind"] == "percentage":
                    numerator = sum(1 for r in included if r["in_numerator"])
                    denominator = len(included)
                    value = pct(numerator, denominator)
                else:
                    numerator = len(included)         # deduped already, so rows = distinct entities
                    denominator = None
                    value = Decimal(numerator)
                cur.execute(CONTRIB_SQL, {"run": run_id, "project": project_id, "kpi": kpi_id,
                                          "period": period_id, "value": value if value is not None else 0,
                                          "numerator": numerator, "denominator": denominator,
                                          "record_count": len(included), "flagged": flg, "duplicate": dup})
                contribution_id = cur.fetchone()[0]
                cur.executemany(RECORD_SQL, [(contribution_id, spec["result_type"], spec["source_table"],
                                              r["source_record_id"], r["entity_id"], r["included"],
                                              r["exclusion_reason"]) for r in rows])
                n += 1
            out[kpi_id] = n
            print(f"{kpi_id:7s} {n:4d} contributions, {len(records):6d} records considered")
        conn.commit()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--period", help="a year (annual grain of the live views), e.g. 2026; default all")
    ap.add_argument("--run", type=int, help="attach to an existing kpi.calc_run; default opens one")
    a = ap.parse_args()
    run_id = a.run
    if run_id is None:
        with db.connect() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO kpi.calc_run (triggered_by, notes, status, finished_at) "
                        "VALUES ('contributions', '{}', 'succeeded', now()) RETURNING calc_run_id")
            run_id = cur.fetchone()[0]
            conn.commit()
    print(f"calc_run {run_id}")
    build(run_id, a.period)


if __name__ == "__main__":
    main()

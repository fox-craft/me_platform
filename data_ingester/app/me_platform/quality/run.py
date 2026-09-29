"""
quality/run.py — data-quality rules over the staged data → kpi.finding.

Rules are SQL that returns (source_table, source_record_id, program_id,
project_id, description). A finding is upserted per (check, source_table,
source_record_id) so re-runs never duplicate; resolved findings stay resolved.
Flagged records are excluded by the engine, never deleted (framework §13).

checks.sql (ssv-warehouse) remains the exploratory/coverage script for the
survey door; the rules below are the automated subset the engine consumes.

    python -m me_platform.quality.run
"""
from __future__ import annotations

import hashlib

from me_platform import db

RULES: dict[str, str] = {
    # proposals decided before they were submitted
    "decided_before_submitted": """
        SELECT 'feed.proposal', source_record_id, program_id, project_id,
               format('decided_on %s precedes submitted_on %s', decided_on, submitted_on)
        FROM feed.proposal WHERE decided_on IS NOT NULL AND decided_on < submitted_on""",
    # register records dated outside their project's life
    "outside_project_dates": """
        SELECT t.tbl, t.id, t.program_id, t.project_id, format('%s outside %s–%s', t.d, p.start_year, p.end_year)
        FROM (
          SELECT 'feed.student' tbl, source_record_id id, program_id, project_id, enrolled_on d FROM feed.student
          UNION ALL SELECT 'feed.training_attendance', source_record_id, program_id, project_id, course_date FROM feed.training_attendance
          UNION ALL SELECT 'feed.variety_release', source_record_id, program_id, project_id, released_on FROM feed.variety_release
          UNION ALL SELECT 'feed.engagement', source_record_id, program_id, project_id, occurred_on FROM feed.engagement
        ) t JOIN org.project p USING (project_id)
        WHERE extract(year FROM t.d) NOT BETWEEN p.start_year AND p.end_year""",
    # percentages out of range
    "percentage_out_of_range": """
        SELECT 'feed.genebank_assessment', source_record_id, program_id, NULL,
               format('compliance_pct %s outside 0–100', compliance_pct)
        FROM feed.genebank_assessment WHERE compliance_pct < 0 OR compliance_pct > 100""",
    # a country a project does not operate in
    "country_not_in_project": """
        SELECT 'feed.training_attendance', a.source_record_id, a.program_id, a.project_id,
               format('country %s not in project countries', a.country_code)
        FROM feed.training_attendance a
        WHERE a.country_code IS NOT NULL
          AND EXISTS (SELECT 1 FROM org.project_country c WHERE c.project_id = a.project_id)
          AND NOT EXISTS (SELECT 1 FROM org.project_country c WHERE c.project_id = a.project_id AND c.country_code = a.country_code)""",
    # the same variety reported under more than one program in a year
    "variety_reported_twice": """
        SELECT 'feed.variety_release', v.source_record_id, v.program_id, v.project_id,
               format('variety %s also released under %s', v.variety_id, o.program_id)
        FROM feed.variety_release v JOIN feed.variety_release o
          ON o.variety_id = v.variety_id AND o.source_record_id < v.source_record_id
         AND extract(year FROM o.released_on) = extract(year FROM v.released_on)""",
    # survey: sex-disaggregated monitoring counts that do not add up (checks.sql #4)
    "mon_counts_inconsistent": """
        SELECT 'kobo.submission', asset_uid || ':' || sub_id, a.project_id, a.project_id, 'mon_reg_total <> mon_reg_m + mon_reg_f'
        FROM ssv.v_mon m JOIN kobo.asset a USING (asset_uid)
        WHERE (mon_reg_total IS NOT NULL OR mon_reg_m IS NOT NULL OR mon_reg_f IS NOT NULL)
          AND coalesce(mon_reg_total, -1) <> coalesce(mon_reg_m, 0) + coalesce(mon_reg_f, 0)""",
    # one respondent, two sexes across their submissions. Every submission of
    # theirs counts, registered or not: sex belongs to the person, so the whole
    # record set is what the views resolve from and the whole record set is what
    # is in conflict. Caught by the
    # disaggregation view refusing to let a sex split overrun its own total
    # (0015, test_a_split_partitions_its_group). The views resolve it to the
    # most recent record so the parts still partition the whole; this is the
    # flag that says they had to, because a resolved contradiction that nobody
    # is told about is a contradiction that never gets fixed at the source.
    "respondent_sex_conflict": """
        SELECT 'ssv.kpi_survey_base', c.rsp_key, max(b.program_id), max(b.project_id),
               format('rsp_sex recorded as %s across %s submissions', c.values, c.n)
        FROM (
          SELECT rsp_key, string_agg(DISTINCT rsp_sex, '/' ORDER BY rsp_sex) AS values, count(*) AS n
          FROM ssv.kpi_survey_base WHERE rsp_sex IS NOT NULL
          GROUP BY rsp_key HAVING count(DISTINCT rsp_sex) > 1
        ) c JOIN ssv.kpi_survey_base b USING (rsp_key)
        GROUP BY c.rsp_key, c.values, c.n""",
    # kobo: source and warehouse counts disagree
    "reconcile_mismatch": """
        SELECT 'kobo.asset', asset_uid, NULL, NULL, format('source %s, warehouse %s', source_count, warehouse_count)
        FROM kobo.reconcile_status WHERE NOT ok""",
}

UPSERT = """
INSERT INTO kpi.finding (finding_id, source, "check", program_id, project_id, source_table, source_record_id, description)
VALUES (%s, 'quality.run', %s, %s, %s, %s, %s, %s)
ON CONFLICT (finding_id) DO UPDATE SET description = EXCLUDED.description
"""


def finding_id(check: str, table: str, rid: str) -> str:
    return "F-" + hashlib.sha1(f"{check}|{table}|{rid}".encode()).hexdigest()[:12]


def run() -> dict[str, int]:
    out = {}
    with db.connect() as conn, conn.cursor() as cur:
        for check, sql in RULES.items():
            try:
                cur.execute(sql)
                rows = cur.fetchall()
            except Exception as e:  # a missing view (e.g. ssv.v_mon before forms are loaded) is not a finding
                conn.rollback()
                print(f"{check:28s} skipped ({str(e).splitlines()[0]})")
                out[check] = -1
                continue
            for table, rid, program_id, project_id, desc in rows:
                # program_id may be a project id for survey rows; resolve
                if program_id and project_id and program_id == project_id:
                    cur.execute("SELECT program_id FROM org.project WHERE project_id = %s", (project_id,))
                    r = cur.fetchone()
                    program_id = r[0] if r else None
                cur.execute(UPSERT, (finding_id(check, table, rid), check, program_id, project_id, table, rid, desc))
            out[check] = len(rows)
            print(f"{check:28s} {len(rows):5d}")
        conn.commit()
    return out


if __name__ == "__main__":
    run()

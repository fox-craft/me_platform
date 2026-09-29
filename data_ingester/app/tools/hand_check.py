#!/usr/bin/env python3
"""Build the hand-checked subset for M&E sign-off: one project, one quarter,
every indicator in the catalogue, as a workbook the reviewer can recount.

    make hand-check PROJECT=YAMCOWPEA-JP PERIOD=2026-Q2
    → docs/hand-check/YAMCOWPEA-JP-2026-Q2.xlsx

The records are read from the source tables themselves (feed.*, and the survey
base view for the Kobo door), with each indicator's selection rule restated
here from the catalogue — not from ssv.kpi_event — so the workbook is a second
route to each figure rather than the engine's own records printed out. The
recount is done by spreadsheet formulas the reviewer can read: a record counts
once per deduplication key, and a percentage's numerator is the keys with at
least one qualifying record (framework §6.2, rule 3).

The script also recounts in Python and compares with kpi.kpi_value; it exits 1
on any disagreement, so a workbook that would ask a reviewer to sign a wrong
figure is never written silently.
"""
import argparse, os, sys
from decimal import Decimal, ROUND_HALF_UP

import psycopg
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "docs", "hand-check")

# kpi_id -> (source table, date column, deduplication key, extra WHERE, qualifying
# expression or None for a count). One entry per quarterly indicator; each is
# the catalogue's definition in the terms of its source table.
RULES = {
    "KPI 4":  ("feed.student", "enrolled_on", "source_record_id", "true", None),
    "KPI 4a": ("feed.student", "enrolled_on", "source_record_id", "true", "sex = 'female'"),
    "KPI 5":  ("feed.student", "thesis_accepted_on", "source_record_id", "thesis_accepted_on IS NOT NULL", None),
    "KPI 5a": ("feed.student", "thesis_accepted_on", "source_record_id", "thesis_accepted_on IS NOT NULL", "sex = 'female'"),
    "KPI 6":  ("survey", "submitted_at", "rsp_key", "registered", None),
    "KPI 6a": ("survey", "submitted_at", "rsp_key", "registered", "rsp_sex = 'female'"),
    "KPI 7":  ("feed.training_attendance", "course_date", "attendee_hash", "attendee_role = 'national_scientist'", None),
    "KPI 7a": ("feed.training_attendance", "course_date", "attendee_hash", "attendee_role = 'national_scientist'", "sex = 'female'"),
    "KPI 8":  ("feed.variety_release", "released_on", "variety_id", "true", None),
    "KPI 11": ("feed.taat_catalogue", "catalogued_on", "innovation_id", "true", None),
    "KPI 12": ("feed.innovation_adoption", "adopted_on", "innovation_id", "true", None),
    "KPI 12s": ("survey", "submitted_at", "rsp_key", "use_freq >= 5", None),
    "KPI 15": ("feed.engagement", "occurred_on", "source_record_id", "engagement_type = 'award'", None),
    "KPI 16": ("feed.engagement", "occurred_on", "source_record_id", "engagement_type = 'invitation'", None),
    "KPI 17": ("feed.engagement", "occurred_on", "coalesce(event_id, source_record_id)", "engagement_type = 'policy_engagement'", None),
    "KPI 18": ("feed.proposal", "coalesce(decided_on, submitted_on)", "source_record_id", "status = 'approved'", "has_gysi"),
    "KPI 19": ("feed.proposal", "coalesce(decided_on, submitted_on)", "source_record_id", "status = 'approved'", "has_climate"),
    "KPI 20": ("feed.proposal", "coalesce(decided_on, submitted_on)", "source_record_id", "status = 'approved'", "has_nutrition"),
}

# Why the rest have no quarterly figure (db/migrations/0011_periods.sql). A
# figure nobody can compute is absent, not zero, and the reviewer checks that too.
NO_QUARTER = {
    "KPI 1": "Publications carry a year and no finer date.",
    "KPI 2": "Publications carry a year and no finer date.",
    "KPI 3": "Publications carry a year and no finer date.",
    "KPI 9": "Genetic gain is reported per year, not per trial date.",
    "KPI 10": "Compliance is a status held on every day, not an event in a quarter.",
    "KPI 13": "An active collaboration is a span, not an event.",
    "KPI 14": "An active collaboration is a span, not an event.",
}

SURVEY_SQL = """
SELECT 'kobo.submission', s.asset_uid || '/' || s.sub_id, s.submitted_at::date, b.{key}, {qual}
FROM ssv.kpi_survey_base b JOIN kobo.submission s USING (asset_uid, sub_id)
WHERE b.project_id = %(project)s AND s.submitted_at::date BETWEEN %(start)s AND %(end)s AND {where}
ORDER BY 3, 2"""

FEED_SQL = """
SELECT '{table}', source_record_id, {date}, {key}, {qual}
FROM {table}
WHERE project_id = %(project)s AND {date} BETWEEN %(start)s AND %(end)s AND {where}
ORDER BY 3, 2"""


def records(cur, kpi, params):
    table, date, key, where, qual = RULES[kpi]
    q = f"coalesce({qual}, false)" if qual else "true"
    sql = (SURVEY_SQL.format(key=key, qual=q.replace("rsp_sex", "b.rsp_sex"), where="b." + where)
           if table == "survey" else FEED_SQL.format(table=table, date=date, key=key, qual=q, where=where))
    cur.execute(sql, params)
    return cur.fetchall()


def recount(rows, percentage):
    keys = {r[3] for r in rows}
    qualifying = {r[3] for r in rows if r[4]}
    if not keys:
        return None, None, None
    if percentage:
        value = (Decimal(100) * len(qualifying) / len(keys)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        return value, len(qualifying), len(keys)
    return Decimal(len(keys)), len(keys), None


HEAD = Font(bold=True)
WRAP = Alignment(wrap_text=True, vertical="top")
TOP = Alignment(vertical="top")
INPUT = PatternFill("solid", fgColor="FFF2CC")   # the cells the reviewer fills in


def sheet(ws, header, widths):
    ws.append(header)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
        ws.cell(1, i).font = HEAD
        ws.cell(1, i).alignment = WRAP
    ws.freeze_panes = "A2"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--period", required=True, help="a quarter, e.g. 2026-Q2")
    a = ap.parse_args()

    with psycopg.connect(os.environ["PG_DSN"]) as conn, conn.cursor() as cur:
        cur.execute("SELECT start_date, end_date FROM org.reporting_period WHERE period_id = %s AND period_type = 'quarterly'",
                    (a.period,))
        span = cur.fetchone()
        if not span:
            sys.exit(f"{a.period} is not a quarterly reporting period")
        cur.execute("SELECT p.name, p.program_id, g.name FROM org.project p JOIN org.program g USING (program_id) "
                    "WHERE p.project_id = %s", (a.project,))
        found = cur.fetchone()
        if not found:
            sys.exit(f"no project {a.project}")
        project_name, program_id, program_name = found
        params = {"project": a.project, "start": span[0], "end": span[1]}
        cur.execute("SELECT kpi_id, kpi_name, unit, agg_rule, dedup_key, counts_people FROM org.kpi ORDER BY sort_order")
        catalogue = cur.fetchall()
        cur.execute("SELECT kpi_id, value, numerator, denominator FROM kpi.kpi_value "
                    "WHERE basis = 'live' AND level = 'project' AND entity_id = %s AND period = %s", (a.project, a.period))
        engine = {k: (v, n, d) for k, v, n, d in cur.fetchall()}
        cur.execute("SELECT max(calc_run_id) FROM kpi.kpi_value")
        run = cur.fetchone()[0]
        cur.execute("SELECT ssv.min_group_size()")
        min_group = cur.fetchone()[0]
        cur.execute("SELECT source_table, source_record_id, string_agg(\"check\", ', ') FROM kpi.finding "
                    "WHERE disposition IN ('open','under_review') AND source_record_id IS NOT NULL GROUP BY 1, 2")
        findings = {(t, r): c for t, r, c in cur.fetchall()}
        by_kpi = {k: records(cur, k, params) for k, *_ in catalogue if k in RULES}

    wb = Workbook()
    about = wb.active
    about.title = "Read me"
    ind = wb.create_sheet("Indicators")
    rec = wb.create_sheet("Records")

    sheet(rec, ["KPI", "Source table", "Source record", "Date", "Deduplication key",
                "Qualifies (1 = yes)", "Counted (first record of its key)", "In numerator (first qualifying record of its key)",
                "Open data-quality finding"], [9, 26, 28, 12, 28, 12, 14, 18, 26])
    r = 2
    for kpi, rows in by_kpi.items():
        for table, record, date, key, qual in rows:
            rec.append([kpi, table, record, date, key, 1 if qual else 0,
                        f'=IF(COUNTIFS($A$2:A{r},A{r},$E$2:E{r},E{r})=1,1,0)',
                        f'=IF(AND(F{r}=1,COUNTIFS($A$2:A{r},A{r},$E$2:E{r},E{r},$F$2:F{r},1)=1),1,0)',
                        findings.get((table, record), "")])
            rec.cell(r, 4).number_format = "yyyy-mm-dd"
            r += 1
    last = max(r - 1, 2)

    sheet(ind, ["KPI", "Indicator", "Method", "Deduplicated by", "Records in the quarter",
                "Recount: keys counted", "Recount: keys in numerator", "Recount: figure",
                "Engine: figure", "Engine: numerator", "Engine: denominator", "Agrees",
                "Dashboard shows", "Why there is no figure", "Reviewer: checked (initials)", "Reviewer: comment"],
          [8, 34, 16, 30, 10, 10, 10, 10, 10, 10, 11, 8, 22, 34, 12, 30])
    problems = []
    for i, (kpi, name, unit, agg, dedup, people) in enumerate(catalogue, 2):
        percentage = agg == "percentage"
        eng = engine.get(kpi, (None, None, None))
        rng = lambda col: f"Records!${col}$2:${col}${last}"
        if kpi in RULES:
            rows = by_kpi[kpi]
            got = recount(rows, percentage)
            if (got[0] is None) != (eng[0] is None) or (got[0] is not None and (
                    Decimal(eng[0]) != got[0] or Decimal(eng[1] or 0) != got[1]
                    or (eng[2] is not None and Decimal(eng[2]) != got[2]))):
                problems.append((kpi, got, eng))
            counted = f'=SUMIFS({rng("G")},{rng("A")},A{i})'
            numer = f'=SUMIFS({rng("H")},{rng("A")},A{i})' if percentage else "—"
            figure = (f'=IF(F{i}=0,"",ROUND(100*G{i}/F{i},1))' if percentage else f'=IF(F{i}=0,"",F{i})')
            method = "% of keys qualifying" if percentage else "count of distinct keys"
            why = "" if rows else "No records for this project in this quarter."
            n_records = f'=COUNTIF({rng("A")},A{i})'
        else:
            if eng[0] is not None:
                problems.append((kpi, "no quarterly figure expected", eng))
            counted = numer = figure = n_records = "—"
            method, why = agg.replace("_", " "), NO_QUARTER.get(kpi, "Not on the quarterly spine.")
        small = people and eng[2] is not None and eng[2] < min_group
        shows = ("—" if eng[0] is None else
                 f"withheld (group of {int(eng[2])}, under {min_group})" if small else "the figure")
        # no figure on either side agrees; a figure on one side only does not
        agrees = (f'=IF(F{i}=0,IF(ISNUMBER(I{i}),"NO","yes"),IF(H{i}=I{i},"yes","NO"))' if kpi in RULES
                  else f'=IF(ISNUMBER(I{i}),"NO","yes")')
        ind.append([kpi, name, method, dedup, n_records, counted, numer, figure,
                    None if eng[0] is None else float(eng[0]),
                    None if eng[1] is None else float(eng[1]),
                    None if eng[2] is None else float(eng[2]),
                    agrees, shows, why, None, None])
        for c in range(1, 17):
            ind.cell(i, c).alignment = WRAP if c in (2, 4, 13, 14, 16) else TOP
        ind.cell(i, 15).fill = ind.cell(i, 16).fill = INPUT

    lines = [
        ("Hand-checked subset", HEAD),
        (f"Project {a.project} — {project_name}", None),
        (f"Programme {program_id} — {program_name}", None),
        (f"Quarter {a.period} ({span[0]:%d %b %Y} to {span[1]:%d %b %Y}), live basis, engine run {run}", None),
        ("", None),
        ("What this is", HEAD),
        ("The contract's manually verified reference dataset: every indicator in the catalogue for one project and one "
         "quarter, recounted from the source records and set beside the figure the engine computed.", None),
        ("", None),
        ("How to check it", HEAD),
        ("1. On Records, check each row against the source register it names (table and record), and that it belongs "
         "to this project and falls inside the quarter.", None),
        ("2. On Records, check that 'Counted' is 1 only on the first record of each deduplication key, and that "
         "'Qualifies' matches the source (for example the student's sex, or the proposal's inclusion flag).", None),
        ("3. On Indicators, the recount columns are formulas over Records. Check that 'Agrees' reads yes on every row, "
         "and that each indicator without a figure gives a reason.", None),
        ("4. Initial the 'Reviewer: checked' cell of each indicator, note anything wrong beside it, and sign below.", None),
        ("", None),
        ("What it does not show", HEAD),
        ("The figures are the live basis, which counts records that carry an open data-quality finding; those records "
         "are marked on Records. The dashboard withholds a people-count share whose group is under "
         f"{min_group}; 'Dashboard shows' says where.", None),
        ("", None),
        ("Sign-off", HEAD),
        ("Reviewer name", None), ("Role", None), ("Date", None),
        ("Result (agreed / agreed with comments / not agreed)", None), ("Signature", None),
    ]
    about.column_dimensions["A"].width = 48
    about.column_dimensions["B"].width = 60
    for n, (text, font) in enumerate(lines, 1):
        cell = about.cell(n, 1, text)
        if font:
            cell.font = font
        if n <= len(lines) - 5 and len(text) > 60:
            about.merge_cells(start_row=n, start_column=1, end_row=n, end_column=2)
            cell.alignment = WRAP
            about.row_dimensions[n].height = 15 * (len(text) // 100 + 1)
        if n > len(lines) - 5:
            about.cell(n, 2).fill = INPUT

    if problems:
        for p in problems:
            print("DISAGREES:", p, file=sys.stderr)
        sys.exit(1)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{a.project}-{a.period}.xlsx")
    wb.save(path)
    with_figure = sum(1 for k in RULES if by_kpi.get(k))
    print(f"{path}: {len(catalogue)} indicators, {with_figure} with records, {last - 1 if r > 2 else 0} records; "
          f"recount agrees with engine run {run}")


if __name__ == "__main__":
    main()

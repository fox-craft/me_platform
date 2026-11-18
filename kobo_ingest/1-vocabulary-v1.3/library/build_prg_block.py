#!/usr/bin/env python3
"""Build the SSV block 25 PRG (programme, project and KPI) from the platform's codes.

Every survey records which programme it serves, which project it belongs to and which KPI it reports on, chosen by the
enumerator from lists whose labels are readable and whose stored values are the platform's codes:

  prg_program  -> Program.code   (library/prg_options/programs.csv, the 13 IITA programmes)
  prg_project  -> Project.code   (library/prg_options/projects.csv, filtered by the chosen programme)
  prg_kpi      -> Kpi.code       (library/prg_options/kpis.csv, PR1 ... PR20)

`prg_kpi` ends in `_kpi`, which the Kobo pipeline reads as the submission's KPI (kobo_pipeline README, "kpi_id").

Projects are added over time: add a row to projects.csv (program_codes = space-separated programme codes the project
belongs to, blank = offered under every programme, stored as 'all': XPath treats a missing
value as no match, so every row must carry one), rebuild and load the block again. Surveys already built keep the
list they copied; only new surveys (or surveys whose PRG group is replaced) see the new project.

    python3 build_prg_block.py                    # writes ../library-blocks-v1.3/25_ssv_prg_block.xlsx
    python3 load_library_version.py load 1.3 --only PRG [--replace]
"""
import csv
import os
import sys

from openpyxl import Workbook

HERE = os.path.dirname(os.path.abspath(__file__))
OPTIONS = os.path.join(HERE, "prg_options")
OUT = os.path.join(HERE, "..", "library-blocks-v1.3", "25_ssv_prg_block.xlsx")
LABEL = "label::English (en)"


def rows(name):
    with open(os.path.join(OPTIONS, name), newline="", encoding="utf-8") as fh:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(fh)]


def main():
    programs, projects, kpis = rows("programs.csv"), rows("projects.csv"), rows("kpis.csv")
    codes = {p["code"] for p in programs}
    for p in projects:
        unknown = set(p["program_codes"].split()) - codes
        if unknown:
            sys.exit(f"projects.csv: {p['code']} names unknown programme(s) {sorted(unknown)}")
    for name, items in (("programs", programs), ("projects", projects), ("kpis", kpis)):
        seen = [i["code"] for i in items]
        if not items or len(seen) != len(set(seen)) or "" in seen or any(" " in c for c in seen):
            sys.exit(f"{name}.csv: needs at least one row, and unique codes without spaces")

    wb = Workbook()
    survey = wb.active
    survey.title = "survey"
    head = ["type", "name", LABEL, f"hint::English (en)", "required", "relevant", "constraint",
            "constraint_message::English (en)", "appearance", "choice_filter", "repeat_count", "calculation", "default"]
    survey.append(head)

    def q(type_, name, label=None, hint=None, required=None, appearance=None, choice_filter=None):
        row = dict.fromkeys(head)
        row.update({"type": type_, "name": name, LABEL: label, "hint::English (en)": hint, "required": required,
                    "appearance": appearance, "choice_filter": choice_filter})
        survey.append([row[h] for h in head])

    q("begin_group", "prg", "Programme, project and KPI",
      "Standardized Survey Vocabulary v1.3 — Module PRG. Keep question names unchanged.")
    q("select_one programs", "prg_program", "Which programme is this survey for?",
      "The answer is stored as the programme code.", "yes", "minimal")
    q("select_one projects", "prg_project", "Which project is this survey for?",
      "Only the projects of the programme chosen above are listed. The answer is stored as the project code.",
      "yes", "minimal", "program_codes='all' or selected(program_codes, ${prg_program})")
    q("select_one kpis", "prg_kpi", "Which KPI does this survey report on?",
      "The answer is stored as the KPI code. A submission reports on one KPI.", "yes", "minimal")
    q("end_group", None)

    choices = wb.create_sheet("choices")
    choices.append(["list_name", "name", LABEL, "program_codes"])
    for p in programs:
        choices.append(["programs", p["code"], f"{p['name']} ({p['code']})", None])
    for p in projects:
        choices.append(["projects", p["code"], f"{p['name']} ({p['code']})", p["program_codes"] or "all"])
    for k in kpis:
        choices.append(["kpis", k["code"], f"{k['code']} · {k['name']}", None])

    wb.save(OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(programs)} programmes, {len(projects)} projects, {len(kpis)} KPIs")


if __name__ == "__main__":
    main()

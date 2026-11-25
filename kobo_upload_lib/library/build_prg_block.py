#!/usr/bin/env python3
"""Build the SSV block 27 PRG (programme, project and KPI) from the platform's codes.

PRG is a regular module of the vocabulary (vocabulary_v1.2.json, crosswalk_v1.2.csv, views): every survey records
which programme it serves, which project it belongs to and which KPI it reports on, chosen by the enumerator from
lists whose labels are readable and whose stored values are the platform's codes. The three questions cascade:

  prg_kpi      -> Kpi.code       (vocabulary/v1.2/prg_options/kpis.csv, PR1 ... PR20): asked first
  prg_program  -> Program.code   (vocabulary/v1.2/prg_options/programs.csv): only the programmes linked to the chosen KPI
                                  (column kpi_codes = space-separated KPI codes; blank = offered for every KPI)
  prg_project  -> Project.code   (vocabulary/v1.2/prg_options/projects.csv): only the projects of the chosen programme
                                  (column program_codes; blank = offered under every programme)

The links are the platform's (Program -> its KPIs, Project -> its programs). export_prg_options.py writes the three
CSVs from the platform's database, so the lists follow what is configured there.

`prg_kpi` ends in `_kpi`, which the Kobo pipeline reads as the submission's KPI (kobo_pipeline README, "kpi_id").

A link column holds the codes it is offered under, space-separated; blank or 'all' = offered under every KPI / programme,
'none' = under none (a programme with no KPI, a project with no programme). Blank is stored as 'all' (XPath treats a missing value as no match, so every row must carry one).
Projects, programmes and links are added over time: update the CSVs (or run export_prg_options.py), rebuild and
load the block again. Surveys already built keep the list they copied; only
new surveys (or surveys whose PRG group is replaced) see the new project.

build_blocks_v1_2.py calls build() with the other modules. On its own:

    python3 build_prg_block.py                    # writes ../vocabulary/v1.2/library-blocks/27_ssv_prg_block.xlsx
    python3 load_library_version.py load 1.2.0 --only PRG [--replace]
"""
import csv
import os
import sys

from openpyxl import Workbook

HERE = os.path.dirname(os.path.abspath(__file__))
OPTIONS = os.path.join(HERE, "..", "vocabulary", "v1.2", "prg_options")
OUT = os.path.join(HERE, "..", "vocabulary", "v1.2", "library-blocks", "27_ssv_prg_block.xlsx")
LABEL = "label::English (en)"
VERSION = "1.2.0"

# the module as it appears in vocabulary/v1.2/vocabulary.json (build_blocks_v1_2.py adds it)
VARS = [
    [
        "prg_program",
        "Programme the survey serves, chosen after the KPI from the programmes linked to that KPI; stored as the programme code (BIO, BREED, …, VCMA)",
        "Coded (programme codes), filtered by prg_kpi",
        "All"
    ],
    [
        "prg_project",
        "Project the survey belongs to, chosen from the projects of the selected programme (after prg_kpi and prg_program); stored as the project code. New projects are added to the list for new surveys only",
        "Coded (project codes), filtered by prg_program",
        "All"
    ],
    [
        "prg_kpi",
        "The one KPI the survey reports on, chosen first from the institutional KPIs (it filters the programmes offered next); stored as the KPI code (PR1 … PR20). A submission reports on one KPI",
        "Coded (KPI codes)",
        "All"
    ]
]
MODULE = {"order": 27, "code": "PRG", "title": "Programme, project and KPI", "prefix": "prg_", "vars": [VARS[2], VARS[0], VARS[1]]}   # asked in this order: kpi, program, project


def rows(name):
    with open(os.path.join(OPTIONS, name), newline="", encoding="utf-8") as fh:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(fh)]


def build(out=OUT, version=VERSION):
    """Write the block; returns the report build_blocks_v1_2.py lists in the README."""
    programs, projects, kpis = rows("programs.csv"), rows("projects.csv"), rows("kpis.csv")
    codes = {p["code"] for p in programs}
    for p in projects:
        unknown = set(p["program_codes"].split()) - codes - {"all", "none"}
        if unknown:
            sys.exit(f"projects.csv: {p['code']} names unknown programme(s) {sorted(unknown)}")
    kpi_codes = {k["code"] for k in kpis}
    for p in programs:
        unknown = set(p.get("kpi_codes", "").split()) - kpi_codes - {"all", "none"}
        if unknown:
            sys.exit(f"programs.csv: {p['code']} names unknown KPI(s) {sorted(unknown)}")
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
      f"Standardized Survey Vocabulary v{version} — Module PRG. Keep question names unchanged.")
    q("select_one kpis", "prg_kpi", "Which KPI does this survey report on?",
      "The answer is stored as the KPI code. A submission reports on one KPI.", "yes", "minimal")
    q("select_one programs", "prg_program", "Which programme is this survey for?",
      "Only the programmes linked to the KPI chosen above are listed. The answer is stored as the programme code.",
      "yes", "minimal", "kpi_codes='all' or selected(kpi_codes, ${prg_kpi})")
    q("select_one projects", "prg_project", "Which project is this survey for?",
      "Only the projects of the programme chosen above are listed. The answer is stored as the project code.",
      "yes", "minimal", "program_codes='all' or selected(program_codes, ${prg_program})")
    q("end_group", None)

    choices = wb.create_sheet("choices")
    choices.append(["list_name", "name", LABEL, "kpi_codes", "program_codes"])
    for k in kpis:
        choices.append(["kpis", k["code"], f"{k['code']} · {k['name']}", None, None])
    for p in programs:
        choices.append(["programs", p["code"], f"{p['name']} ({p['code']})", p.get("kpi_codes") or "all", None])
    for p in projects:
        choices.append(["projects", p["code"], f"{p['name']} ({p['code']})", None, p["program_codes"] or "all"])

    wb.save(out)
    print(f"wrote {os.path.relpath(out)}: {len(programs)} programmes, {len(projects)} projects, {len(kpis)} KPIs")
    return {"questions": 3, "placeholders": []}


def main():
    build()


if __name__ == "__main__":
    main()

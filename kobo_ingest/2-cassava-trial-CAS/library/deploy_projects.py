#!/usr/bin/env python3
"""Create and deploy KoboToolbox projects from the source questionnaires that
have been rebuilt from the library blocks (examples/*_from_blocks.xlsx).

Each project is the source questionnaire re-expressed in the Standardized
Survey Vocabulary: block questions keep their canonical names, so a pulled
submission lands in the warehouse without per-project mapping.

The table below lists every questionnaire in source_questionnaires/, in folder
order, with its vocabulary source code. A row whose form is None has no
builder yet; add one in examples/ and fill in the row.

Configuration (environment), as for kobo_sync.py:
  KOBO_URL    base URL of the KPI server, default https://kf.kobotoolbox.org
  KOBO_TOKEN  API token (Account settings -> Security -> API key)

Usage (from the library/ folder):
  python3 deploy_projects.py                 create and deploy every project with a form
  python3 deploy_projects.py AC UG           only these source codes
  python3 deploy_projects.py --first 5       the first five questionnaires in the table
  python3 deploy_projects.py --draft         create the projects but do not deploy them
  python3 deploy_projects.py --update        load the current form into an existing project and
                                             redeploy it as a new version (keeps its submissions)
  python3 deploy_projects.py --replace       delete a project of the same name first
                                             (its submissions are deleted with it)
  python3 deploy_projects.py --list          show the table and exit
  python3 deploy_projects.py --check         only check the forms (no server needed); also takes
                                             paths to other forms: --check my_form.xlsx

Without --update or --replace, a project whose name already exists is skipped.

Every form is checked before it is uploaded: it must carry the core fields
(consent, adm_adm1, rsp_sex and a respondent ID, each required and in its adm or
rsp group; see CORE in ssvlib.py), or name the ones it goes without in an
ssv_exempt calculate. A form that fails is not uploaded, and the run ends with
exit code 1. This also covers forms made by hand or in the Kobo form builder.
"""
import os
import sys
import time

import requests
from openpyxl import load_workbook

from ssvlib import core_problems

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "examples")
KOBO_URL = os.environ.get("KOBO_URL", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")
RWA, UGA = {"label": "Rwanda", "value": "RWA"}, {"label": "Uganda", "value": "UGA"}

# (code, source questionnaire file, project name, form in examples/ or None, country)
PROJECTS = [
    ("AC", "Analogue campaign feedback survey V1.pdf",
     "ICT4BXW Analogue Campaign Feedback Survey (SSV)", "ac_from_blocks.xlsx", RWA),
    ("UG", ("Analysing Expert Perceptions Of Farmer Business Models In Context Of Climate Smart Agriculture Technology Adoption. "
      "A SWOT-AHP Analysis Of Smallholder Coffee Farmers In Uganda.pdf"),
     "Expert Perceptions of Farmer Business Models, SWOT-AHP (SSV)", "ug_from_blocks.xlsx", UGA),
    ("CB", "CHARTBOT_USER_SURVEY.pdf",
     "ICT4BXW Chatbot User Survey (SSV)", "cb_from_blocks.xlsx", RWA),
    ("EF2", "Endline_Farmer_Surve_II_FINAL.pdf",
     "ICT4BXW Endline Farmer Survey II (SSV)", "ef2_from_blocks.xlsx", RWA),
    ("EF1", "Endline_Farmer_Survey_2023.pdf",
     "ICT4BXW Endline Farmer Survey 2023 (SSV)", "ef1_from_blocks.xlsx", RWA),
    ("EF0", "Endline_Farmer_Survey.pdf", "ICT4BXW Endline Farmer Survey (SSV)", "ef0_from_blocks.xlsx", RWA),
    ("SNS", "ERAAL Activity - Social Network Study 2025.pdf", "ERAAL Social Network Study 2025 (SSV)", "sns_from_blocks.xlsx", UGA),
    ("FIS", "Farmer_Impact_Survey_Final.pdf", "ICT4BXW Farmer Impact Survey (SSV)", "fis_from_blocks.xlsx", RWA),
    ("NSC", "Follow up new Scaling Champions.pdf", "ICT4BXW Follow-up of New Scaling Champions (SSV)", "nsc_from_blocks.xlsx", RWA),
    ("TR2", "GIZE4D-IITA-OLAM LI PROJECT - TRACER II SURVEY PROTOCOL.pdf",
     "GIZ E4D-IITA-Olam Tracer II Survey (SSV)", "tracer_ii_from_blocks.xlsx", UGA),
    ("TRD", "GIZE4D-IITA-OLAM LI PROJECT -DEMORGRAPHIC-INFORMATION.pdf",
     "GIZ E4D-IITA-Olam Demographic Information (SSV)", "trd_from_blocks.xlsx", UGA),
    ("GST", "GSTIC - Safeguarding Carbon Sinks and their Sequestration with Agro-Tech Solutions in Western Uganda.pdf", "GSTIC Carbon Sinks, Western Uganda (SSV)", "gst_from_blocks.xlsx", UGA),
    ("FBL", "ICT4BXW-Baseline-Survey.pdf", "ICT4BXW Baseline Survey (SSV)", "fbl_from_blocks.xlsx", RWA),
    ("FPB", "ICT4BXW-FarmerPromotorBaseline-Survey.pdf", "ICT4BXW Farmer Promoter Baseline Survey (SSV)", "fpb_from_blocks.xlsx", RWA),
    ("RSR", "IITA_Rwanda_Staff_Retreat_2024.pdf", "IITA Rwanda Staff Retreat 2024 (SSV)", "rsr_from_blocks.xlsx", RWA),
    ("ICT", "Online Survey to Access the Extent of Use of ICT Decision Support Tools_apps by User.pdf",
     "Annual Outcome and Practice-Adoption Survey, Uganda (SSV)", "ugo_from_blocks.xlsx", UGA),
    ("PSF", "Post_ICT4BXW_SC_SE_Follow_UP.pdf", "Post-ICT4BXW SC/SE Follow-up (SSV)", "psf_from_blocks.xlsx", RWA),
    ("RED", "REDAA PROJECT - BASELINE SURVEY TOOL, 2024.pdf", "REDAA Baseline Survey 2024 (SSV)", "red_from_blocks.xlsx", UGA),
    ("RDE", ("Restoring Degraded Environments for Improved Livelihoods in Refugee Settlements and Host Communities "
      "in Uganda.pdf"),
     "Restoring Degraded Environments, Refugee Settlements (SSV)", "rde_from_blocks.xlsx", UGA),
    ("SCF", "SC_Follow_UP_V2.pdf", "ICT4BXW Scaling Champion Follow-up V2 (SSV)", "scf_from_blocks.xlsx", RWA),
    ("AOS", "USAID ERAAL ACTIVITY_IITA-NARO ANNUAL OUTCOME SURVEY-2024_v7.pdf",
     "USAID ERAAL Annual Outcome Survey 2024 (SSV)", "aos_from_blocks.xlsx", UGA),
]


def api(session, method, path, **kw):
    url = path if path.startswith("http") else f"{KOBO_URL}/api/v2/{path}"
    resp = session.request(method, url, timeout=120, **kw)
    if resp.status_code >= 400:
        raise SystemExit(f"{method} {url} -> {resp.status_code}: {resp.text[:500]}")
    return resp.json() if resp.content else None


def existing_projects(session):
    found, url = {}, "assets/?q=asset_type:survey&limit=200&format=json"
    while url:
        page = api(session, "GET", url)
        for a in page["results"]:
            found.setdefault(a["name"], []).append(a)
        url = page.get("next")
    return found


def import_form(session, path, name, into=None):
    """Upload an XLSForm as a new project, or into the existing project `into`
    (a uid); wait for the background import; return the asset uid."""
    data = {"library": "false", "name": name}
    if into:
        data["destination"] = f"{KOBO_URL}/api/v2/assets/{into}/"
    with open(path, "rb") as f:
        task = api(session, "POST", "imports/", data=data,
                   files={"file": (os.path.basename(path), f,
                                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    url = f"imports/{task['uid']}/"
    for _ in range(60):
        task = api(session, "GET", url)
        if task["status"] == "complete":
            return into or task["messages"]["created"][0]["uid"]
        if task["status"] == "error":
            raise SystemExit(f"import of {path} failed: {task['messages']}")
        time.sleep(1)
    raise SystemExit(f"import of {path} did not finish")


def form_problems(path):
    """core_problems() for an XLSForm file. Column headers may carry a
    language (label::English (en)); only type, name, required and calculation
    are read."""
    rows = load_workbook(path, read_only=True)["survey"].iter_rows(values_only=True)
    head = [str(h or "").strip().lower() for h in next(rows)]
    return core_problems([dict(zip(head, row)) for row in rows if any(row)])


def check(path, label):
    problems = form_problems(path)
    for p in problems:
        print(f"FAIL   {label}: {p}")
    return not problems


def main():
    args = sys.argv[1:]
    if "--list" in args:
        for i, (code, src, name, form, _) in enumerate(PROJECTS, 1):
            print(f"{i:2} {code:4} {form or '(no form yet)':28} {src}")
        return
    if "--check" in args:
        files = [a for a in args if a.lower().endswith((".xlsx", ".xls"))]
        codes = {a.upper() for a in args if not a.startswith("--") and a not in files}
        targets = [(f, f) for f in files] + [(os.path.join(EXAMPLES, form), code) for code, _, _, form, _ in PROJECTS
                                             if form and (codes or not files) and (not codes or code in codes)]
        bad = [label for path, label in targets if not check(path, label)]
        print(f"{len(targets) - len(bad)} of {len(targets)} forms carry the core fields")
        sys.exit(1 if bad else 0)
    if not KOBO_TOKEN:
        raise SystemExit("Set KOBO_TOKEN (and KOBO_URL for a server other than kf.kobotoolbox.org).")
    replace, update, draft = "--replace" in args, "--update" in args, "--draft" in args
    rows = PROJECTS
    if "--first" in args:
        rows = rows[: int(args[args.index("--first") + 1])]
    only = {a.upper() for a in args if not a.startswith("--") and not a.isdigit()}
    if only:
        rows = [p for p in rows if p[0] in only]

    session = requests.Session()
    session.headers["Authorization"] = f"Token {KOBO_TOKEN}"
    session.headers["Accept"] = "application/json"
    have = existing_projects(session)

    failed = []
    for code, src, name, form, country in rows:
        if not form:
            print(f"none   {code}: no block-built form yet ({src})")
            continue
        if not check(os.path.join(EXAMPLES, form), code):
            failed.append(code)
            continue
        if name in have and update:
            uid = have[name][0]["uid"]
            import_form(session, os.path.join(EXAMPLES, form), name, into=uid)
            api(session, "PATCH", f"assets/{uid}/", json={"name": name})  # the import renames it to the form title
            version = api(session, "GET", f"assets/{uid}/")["version_id"]
            api(session, "PATCH", f"assets/{uid}/deployment/", json={"active": True, "version_id": version})
            print(f"updated  {code:4} {name} -> {KOBO_URL}/#/forms/{uid}/summary")
            continue
        if name in have:
            if not replace:
                print(f"skip   {name} (already exists; use --update to redeploy or --replace to recreate)")
                continue
            for old in have[name]:
                api(session, "DELETE", f"assets/{old['uid']}/")
        uid = import_form(session, os.path.join(EXAMPLES, form), name)
        api(session, "PATCH", f"assets/{uid}/", json={
            "name": name,
            "settings": {"description": (f"{src[:-4]} (vocabulary source {code}), rebuilt from the Standardized Survey "
                                         f"Vocabulary v1.2 library blocks. Form: library/examples/{form}."),
                         "sector": {"label": "Agriculture", "value": "Agriculture"}, "country": [country]},
        })
        state = "created"
        if not draft:
            api(session, "POST", f"assets/{uid}/deployment/", json={"active": True})
            state = "deployed"
        print(f"{state:8} {code:4} {name} -> {KOBO_URL}/#/forms/{uid}/summary")
    if failed:
        raise SystemExit(f"not uploaded, core fields missing: {' '.join(failed)}")


if __name__ == "__main__":
    main()

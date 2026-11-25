#!/usr/bin/env python3
"""Deploy the SSV scaling-event report (SEV) as one KoboToolbox project per IITA
project, and load the migrated AID-I / RUNRES events into them.

One Kobo project per IITA project, because the warehouse links each Kobo asset to
one org.project (kobo.asset.project_id): a shared form would credit every event to
one project. Each project gets the event form of the SSV version (forms/scaling-events-SEV/v<MAJOR.MINOR>/sev_from_blocks.xlsx) with
its own title and form ID, and evt_project defaulting to its code.

Data: forms/scaling-events-SEV/data/sev_submissions.json, written by examples/migrate_sev_v12.py
(one submission per event, participants as instances of evt/evt_participants).
Those files stay on this machine (see .gitignore).

From kobo_upload_lib/, with the addresses and tokens in .env (see its README):

    ./run.sh --as manager library/deploy_sev.py --only deploy --collector ENUMERATOR_USERNAME
    ./run.sh library/deploy_sev.py --only submit
    (--ssv-version selects the form version, default 1.2.0)

Old style, with the tokens exported:

    export KOBO_URL=https://kf.kobotoolbox.org      # KC_URL is derived (kc.)
    KOBO_TOKEN=$(cat ~/.kobo/owner_token) \\
    KOBO_SUBMIT_TOKEN=$(cat ~/.kobo/synth_token) \\
    python3 library/deploy_sev.py

Steps (each can be run alone with --only deploy|submit): deploy creates and deploys
the three projects (skipped if they exist; --update re-imports) and grants the
submitting account "Add submissions" (--collector USERNAME, or the owner of
KOBO_SUBMIT_TOKEN); submit sends one submission per event, with a fixed instanceID
per event so a re-run skips what is already there. --dry-run writes the XML to
./deploy_out/SEV_<project>/ instead. Kobo cannot backdate _submission_time; the
event date is in today, evt_start and evt_end.

Note: evt_list_consent is blank in the migrated events (unknown in the source), and
the form shows the participant list only when it is yes. The participants are in the
submissions and the warehouse, but editing these records in the web form would hide
them: correct them through the API, or re-run the migration and this script.
"""
import json
import os
import sys
import tempfile
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from deploy_cas_pvam import grant_submit, submission_xml  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, ".."))
SEV = os.path.join(ROOT, "forms", "scaling-events-SEV")
DATA = os.path.join(SEV, "data", "sev_submissions.json")
PART = "evt/evt_participants"
DEFAULT_SSV_VERSION = "1.2.0"
SSV_VERSION = DEFAULT_SSV_VERSION
FORM = None
PROJECTS = {}
SITES = {   # evt_project code -> (Kobo project name, form id stem, country)
    "aid_i_glr": ("AID-I GLR (Burundi) - scaling events", "sev_aid_i_glr", ("Burundi", "BDI")),
    "aid_i_moz": ("AID-I Mozambique - scaling events", "sev_aid_i_moz", ("Mozambique", "MOZ")),
    "runres_ii": ("RUNRES Phase II (Rwanda) - scaling events", "sev_runres_ii", ("Rwanda", "RWA")),
}


def use_version(version):
    """Select the SSV version: the form forms/scaling-events-SEV/v<MAJOR.MINOR>/, project names and form ids."""
    global SSV_VERSION, FORM
    major_minor = ".".join(version.split(".")[:2])
    FORM = os.path.join(SEV, f"v{major_minor}", "sev_from_blocks.xlsx")
    if not os.path.exists(FORM):
        raise SystemExit(f"no scaling-event form for SSV v{major_minor}: {FORM}")
    SSV_VERSION = version
    stamp = "ssv" + major_minor.replace(".", "")
    PROJECTS.clear()
    for code, (name, stem, country) in SITES.items():
        PROJECTS[code] = (f"{name} (SSV v{version})", f"{stem}_{stamp}", country)


def project_form(code):
    """Copy of the event form with this project's title, form ID and evt_project default."""
    from openpyxl import load_workbook
    name, form_id, _ = PROJECTS[code]
    wb = load_workbook(FORM)
    ws = wb["survey"]
    head = [c.value for c in ws[1]]
    for row in ws.iter_rows(min_row=2):
        if row[head.index("name")].value == "evt_project":
            row[head.index("default")].value = code
    st = wb["settings"]
    sh = [c.value for c in st[1]]
    st.cell(2, sh.index("form_title") + 1, name.replace(f" (SSV v{SSV_VERSION})", ""))
    st.cell(2, sh.index("form_id") + 1, form_id)
    path = os.path.join(tempfile.mkdtemp(), f"{form_id}.xlsx")
    wb.save(path)
    return path


def events():
    subs = json.load(open(DATA, encoding="utf-8"))
    for s in subs:
        row = {k: v for k, v in s.items() if k != PART}
        row["adm/adm_ssv_version"] = SSV_VERSION           # the version the form is deployed as, whatever the data file says
        reps = {PART: [{k.split("/")[-1]: v for k, v in inst.items()} for inst in s.get(PART, [])]}
        yield s["evt/evt_project"], s["evt/evt_id"], row, reps


def send_events(requests, code, uid, version, version_calc, submitter, submit_url, formhub_uuid=None):
    """Send the migrated events of project `code` to `submit_url` (the OpenRosa /submission address)."""
    sent = dup = 0
    for c, eid, row, reps in events():
        if c != code:
            continue
        iid = "uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"{uid}/SEV/{eid}"))
        xml = submission_xml(uid, version, version_calc, row, reps, iid=iid, formhub_uuid=formhub_uuid)
        files = {"xml_submission_file": ("submission.xml", xml.encode(), "text/xml")}
        resp = None
        for attempt in range(1, 6):
            try:
                resp = submitter.post(submit_url, headers={"X-OpenRosa-Version": "1.0"}, timeout=300, files=files)
            except requests.RequestException as e:
                print(f"  {eid}: {e.__class__.__name__}, retry {attempt}/5", flush=True)
                time.sleep(5 * attempt)
                continue
            if resp.status_code >= 500:
                print(f"  {eid}: server {resp.status_code}, retry {attempt}/5", flush=True)
                time.sleep(5 * attempt)
                continue
            break
        if resp is not None and resp.status_code in (200, 202) and "duplicate" in resp.text.lower():
            dup += 1
            continue
        if resp is None or resp.status_code not in (201, 202):
            raise SystemExit(f"{eid} ({code}) -> {resp.status_code if resp is not None else 'no response'}: "
                             f"{(resp.text if resp is not None else '')[:500]}\nre-run to continue: events already sent are skipped")
        sent += 1
    return sent, dup


def main():
    args = sys.argv[1:]
    use_version(args[args.index("--ssv-version") + 1] if "--ssv-version" in args else DEFAULT_SSV_VERSION)
    only = args[args.index("--only") + 1] if "--only" in args else None
    steps = {only} if only else {"deploy", "submit"}
    dry, update = "--dry-run" in args, "--update" in args
    collector = args[args.index("--collector") + 1] if "--collector" in args else None
    if not os.path.exists(DATA):
        raise SystemExit(f"no migrated events at {DATA}: run examples/migrate_sev_v12.py first (see forms/scaling-events-SEV/README.md)")

    if dry:
        n = {}
        for code, eid, row, reps in events():
            d = os.path.join(os.getcwd(), "deploy_out", f"SEV_{code}")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, f"{eid}.xml"), "w", encoding="utf-8") as f:
                f.write(submission_xml(PROJECTS[code][1], "1", None, row, reps))
            n[code] = n.get(code, 0) + 1
        for code, k in n.items():
            print(f"wrote  {PROJECTS[code][0]}: {k} events -> deploy_out/SEV_{code}/")
        return

    import requests
    import deploy_projects as dp
    import synth_submissions as ss
    collector_link = (args[args.index("--collector-link") + 1] if "--collector-link" in args
                      else os.environ.get("KOBO_COLLECTOR_URL") or "").rstrip("/")
    if collector_link:
        # An enumerator's own address (https://kc.../collector/<token>, from the Forms page or their email): no Kobo
        # account or API token. A collector reaches one form, so name the project: --project aid_i_glr|aid_i_moz|runres_ii.
        project = args[args.index("--project") + 1] if "--project" in args else None
        if steps != {"submit"} or project not in PROJECTS:
            raise SystemExit("--collector-link only sends data: use --only submit --project " + "|".join(PROJECTS))
        uid, version, version_calc, formhub_uuid = ss.collector_xform(collector_link)
        if not formhub_uuid:
            raise SystemExit(f"the form behind {collector_link} has no <formhub><uuid>: a data collector's address cannot identify it")
        sent, dup = send_events(requests, project, uid, version, version_calc, requests.Session(), f"{collector_link}/submission",
                                formhub_uuid)
        extra = f", {dup} already there" if dup else ""
        print(f"sent   {PROJECTS[project][0]}: {sent} events{extra} (as a data collector, form {uid})")
        return
    token, submit_token = os.environ.get("KOBO_TOKEN"), os.environ.get("KOBO_SUBMIT_TOKEN")
    if not token or ("submit" in steps and not submit_token):
        raise SystemExit("Set KOBO_TOKEN and KOBO_SUBMIT_TOKEN (and KOBO_URL for a server other than kf.kobotoolbox.org).")
    session = requests.Session()
    session.headers.update({"Authorization": f"Token {token}", "Accept": "application/json"})
    if not collector and submit_token and "--no-collector" not in args:
        me = requests.get(f"{dp.KOBO_URL}/me/", headers={"Authorization": f"Token {submit_token}"}, timeout=60)
        if me.status_code == 200 and me.json().get("username"):
            collector = me.json()["username"]
            print(f"submitting account: {collector}")
            owner = session.get(f"{dp.KOBO_URL}/me/", timeout=60).json().get("username")
            if collector == owner:      # submitting as the owner, who already has every permission
                collector = None
    have = dp.existing_projects(session)
    uids = {}
    for code, (name, form_id, country) in PROJECTS.items():
        if name in have and not ("deploy" in steps and update):
            uids[code] = have[name][0]["uid"]
            if "deploy" in steps:
                print(f"skip   '{name}' exists -> {dp.KOBO_URL}/#/forms/{uids[code]}/summary (use --update)")
            continue
        if "deploy" not in steps:
            raise SystemExit(f"project '{name}' not found; run the deploy step first")
        path = project_form(code)
        if name in have:
            uid = have[name][0]["uid"]
            dp.import_form(session, path, name, into=uid)
            version = dp.api(session, "GET", f"assets/{uid}/")["version_id"]
            dp.api(session, "PATCH", f"assets/{uid}/deployment/", json={"active": True, "version_id": version})
            print(f"updated '{name}'")
        else:
            uid = dp.import_form(session, path, name)
            dp.api(session, "PATCH", f"assets/{uid}/", json={"name": name, "settings": {
                "description": f"Scaling-event report built from the SSV v{SSV_VERSION} library blocks (ADM, EVT, INV, CLS): "
                               "one submission per event, participants as a repeat. Events migrated from the "
                               "earlier one-row-per-participant form by examples/migrate_sev_v12.py.",
                "country": [{"label": country[0], "value": country[1]}]}})
            dp.api(session, "POST", f"assets/{uid}/deployment/", json={"active": True})
            print(f"deployed '{name}' -> {dp.KOBO_URL}/#/forms/{uid}/summary")
        uids[code] = uid
        if collector and "--no-collector" not in args:
            grant_submit(session, dp, uid, collector)

    if "submit" in steps:
        submitter = requests.Session()
        submitter.headers["Authorization"] = f"Token {submit_token}"
        forms = {code: ss.fetch_xform(session, uid) for code, uid in uids.items()}
        for code, uid in uids.items():
            version, version_calc = forms[code]
            sent, dup = send_events(requests, code, uid, version, version_calc, submitter, f"{ss.KC_URL}/submission")
            extra = f", {dup} already there" if dup else ""
            print(f"sent   {PROJECTS[code][0]}: {sent} events{extra} -> {dp.KOBO_URL}/#/forms/{uid}/data/table")


if __name__ == "__main__":
    main()

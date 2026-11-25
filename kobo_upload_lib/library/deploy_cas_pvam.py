#!/usr/bin/env python3
"""Deploy the BioSSA cassava trial form (CAS) and the pVAM KII guide (PVM) to a KoboToolbox server and
load their migrated legacy records.

One script for every SSV version: the form of a version is forms/cassava-trial-CAS/v<MAJOR.MINOR>/cas_from_blocks.xlsx
(and pvam_from_blocks.xlsx where one exists), chosen with --ssv-version (default 1.2.0). The project is named
'... (SSV v<version>)' and every record is stamped adm_ssv_version = <version>. The legacy data (forms/cassava-trial-CAS/data)
is the same for every version.

Reuses deploy_projects.py (import + deploy) and synth_submissions.py (form version lookup, OpenRosa submission)
from this folder. From kobo_upload_lib/, with the addresses and tokens in .env (see its README):

    D=forms/cassava-trial-CAS/data
    ./run.sh --as manager library/deploy_cas_pvam.py --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" \\
        --only deploy --collector ENUMERATOR_USERNAME
    ./run.sh --as manager library/deploy_cas_pvam.py --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" --only media
    ./run.sh library/deploy_cas_pvam.py --form CAS --data $D --plots $D/plots.csv --site ibadan "IITA Ibadan" --only submit

--form CAS (or PVM) limits every step to one form. --ssv-version 1.0 deploys the v1.0 form instead (its own project).
--plots FILE attaches that plots.csv in the media step instead of building it from the migrated data.

Sending as an enumerator, with the personal link only (no Kobo account or API token): an enumerator's Enketo web
link (https://ee.../x/<id>) is a web page and cannot be scripted, but the same person's data-collector link also has a
KoboCollect server address, https://kc.../collector/<token>, shown on the Forms page and in the email they receive.
That address is an OpenRosa endpoint whose token is the credential, so:

    ./run.sh library/deploy_cas_pvam.py --form CAS --data $D --site ibadan "IITA Ibadan" --only submit \\
        --collector-link https://kc.iita.org/collector/<token>        # or KOBO_COLLECTOR_URL in .env

The form behind the address is found from it (one form per collector), so KOBO_TOKEN and KOBO_SUBMIT_TOKEN are not
needed, and the records are logged under that collector's name. Only the submit step; the project must already exist
and the person be assigned to it in the platform. --collector-link needs --form CAS or --form PVM.

Steps (each can be run alone with --only deploy|media|submit):
  deploy   create and deploy the projects (skipped if they exist; --update re-imports into the existing project).
           --site CODE "Label" replaces the placeholder trial-site list of the cassava form with one site and stamps
           it on every record; the treatment list is replaced with the codes found in the data (C1, C2, CF, S1-S7).
           The account that sends the data gets "Add submissions": --collector USER, else the owner of
           KOBO_SUBMIT_TOKEN, or nobody with --no-collector.
  media    attach plots.csv, built from the migrated records, to the cassava project (the register lookup reads it).
  submit   send one submission per plot visit (1,820) and per interview (19, or 14 with --skip-tests), repeats
           included. --with-audio downloads each interview's recordings from the legacy project (KOBO_LEGACY_TOKEN, else
           KOBO_TOKEN) and attaches them. Kobo cannot backdate _submission_time; the interview date is in
           start/end/today and adm_date. --start N resumes. Re-running skips records already sent.
  --dry-run writes the XML to ./deploy_out/ instead of sending.

Needs: requests, openpyxl. Kobo refuses submissions from a superuser, so KOBO_SUBMIT_TOKEN must belong to a regular
account (an enumerator).
"""
import csv
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)                        # deploy_projects.py, synth_submissions.py live beside this script
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FORMS = os.path.join(ROOT, "forms", "cassava-trial-CAS")

DEFAULT_SSV_VERSION = "1.2.0"
CAS_FORM = PVAM_FORM = CAS_NAME = PVAM_NAME = None
SSV_VERSION = DEFAULT_SSV_VERSION


def use_version(version):
    """Select the SSV version of the forms: forms/cassava-trial-CAS/v<MAJOR.MINOR>/ and the names and stamp."""
    global CAS_FORM, PVAM_FORM, CAS_NAME, PVAM_NAME, SSV_VERSION
    major_minor = ".".join(version.split(".")[:2])
    folder = os.path.join(FORMS, f"v{major_minor}")
    if not os.path.isdir(folder):
        have = sorted(d[1:] for d in os.listdir(FORMS) if d.startswith("v"))
        raise SystemExit(f"no forms for SSV v{major_minor} in {FORMS} (available: {', '.join(have)})")
    SSV_VERSION = version
    CAS_FORM = os.path.join(folder, "cas_from_blocks.xlsx")
    PVAM_FORM = os.path.join(folder, "pvam_from_blocks.xlsx")
    CAS_NAME = f"BioSSA Season 02 WB3 Cassava 2024 CAS1 (SSV v{version})"
    PVAM_NAME = f"pVAM KII guide, Northern Nigeria (SSV v{version})"


TREATMENTS = [("C1", "C1"), ("C2", "C2"), ("CF", "CF")] + [(f"S{i}", f"S{i}") for i in range(1, 8)]
CAS_REPEATS = {  # repeat path in the form -> (csv file, columns)
    "plt/plt_per_plant/plt_plants": ("cas_plants.csv", ["plant_no", "plant_height_cm", "plant_stems_n", "plant_leaves_n"]),
    "plt/plt_hv/plt_hv_fractions": ("cas_harvest_fractions.csv", ["hv_fraction", "hv_count", "hv_mass", "hv_mass_unit", "hv_sample_mass_g"]),
}
SKIP_COLS = {"legacy_submission_id", "legacy_index", "legacy_test_record"}

def trl_path(k):
    """A legacy CAS path (plt/...) -> its SSV path (trl/...); other paths unchanged."""
    if k == "plt/plt_stand":
        return "trl/plt_stand"
    if k.startswith("plt/"):
        return "trl/" + k[4:].replace("plt_", "trl_")
    return k


def to_trl(code, row, reps):
    row = {trl_path(k): v for k, v in row.items()}
    reps = {trl_path(p): insts for p, insts in reps.items()}
    row["adm/adm_ssv_version"] = SSV_VERSION
    if code == "CAS" and row.get("adm/adm_mode") in ("monitoring", "", None):
        row["adm/adm_mode"] = "field_measurement"
    if code == "PVM":
        row["adm/adm_audio"] = "yes"
    return row, reps


# ------------------------------------------------------------------ XML

class Node(dict):
    """Nested dict of path -> value/children, rendered as XML in insertion order."""

    def put(self, path, value):
        parts = path.split("/")
        node = self
        for p in parts[:-1]:
            node = node.setdefault(p, Node())
        node[parts[-1]] = value

    def render(self):
        out = []
        for k, v in self.items():
            if isinstance(v, list):               # repeat instances
                for inst in v:
                    out.append(f"<{k}>{inst.render()}</{k}>")
            elif isinstance(v, Node):
                out.append(f"<{k}>{v.render()}</{k}>")
            elif v not in (None, ""):
                out.append(f"<{k}>{escape(str(v))}</{k}>")
        return "".join(out)


def submission_xml(uid, version, version_calc, row, repeats, site=None, iid=None, formhub_uuid=None):
    tree = Node()
    for k, v in row.items():
        if k in SKIP_COLS or k.endswith("_url") or k.startswith("_"):
            continue
        if site and k == "adm/adm_adm1" and not v:
            v = site
        if k in ("start", "end") and v:
            v = str(v).replace(" ", "T")      # XForm dateTime
        tree.put(k, v)
    for path, instances in repeats.items():
        tree.put(path, [Node((c, val) for c, val in inst.items() if val not in (None, "")) for inst in instances])
    iid = iid or f"uuid:{uuid.uuid4()}"
    ver = f"<__version__>{version_calc}</__version__>" if version_calc else ""
    return (f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<{uid} xmlns:jr="http://openrosa.org/javarosa" xmlns:orx="http://openrosa.org/xforms" '
            f'id="{uid}" version="{escape(version)}"><formhub>{f'<uuid>{formhub_uuid}</uuid>' if formhub_uuid else '<uuid/>'}</formhub>{tree.render()}{ver}'
            f'<meta><instanceID>{iid}</instanceID></meta></{uid}>')


def load_records(data, name):
    with open(os.path.join(data, name), newline="") as f:
        return list(csv.DictReader(f))


def cas_records(data):
    visits = load_records(data, "cas_visits.csv")
    reps = {}
    for path, (fname, cols) in CAS_REPEATS.items():
        for r in load_records(data, fname):
            key = (r["legacy_submission_id"], r["legacy_index"])
            reps.setdefault(key, {}).setdefault(path, []).append({c: r[c] for c in cols})
    for v in visits:
        key = (v["legacy_submission_id"], v["legacy_index"])
        yield v, reps.get(key, {})


def pvam_records(data, skip_tests):
    for r in load_records(data, "pvam_interviews.csv"):
        if skip_tests and r.get("legacy_test_record") == "yes":
            continue
        yield r, {}


# ------------------------------------------------------------------ form edits

def patched_cas_form(site):
    """Copy of the cassava XLSForm with the real treatment codes and, when given, one trial site."""
    from openpyxl import load_workbook
    wb = load_workbook(CAS_FORM)
    ws = wb["choices"]
    rows = [list(r) for r in ws.iter_rows(min_row=2, values_only=True)]
    keep = [r for r in rows if r[0] not in ("arm", "adm1" if site else None)]
    keep += [["arm", code, label, "", "", ""] for code, label in TREATMENTS]
    if site:
        keep.append(["adm1", site[0], site[1], "", "", ""])
    ws.delete_rows(2, ws.max_row)
    for r in keep:
        ws.append(r)
    path = os.path.join(tempfile.mkdtemp(), "cas_from_blocks.xlsx")
    wb.save(path)
    return path


def plots_csv(data, out_path):
    seen = {}
    for v in load_records(data, "cas_visits.csv"):
        seen.setdefault(v["plt/plt_id/plt_plot_id"], {
            "plot_id": v["plt/plt_id/plt_plot_id"], "country": v["plt/plt_id/plt_country"], "year": v["plt/plt_id/plt_year"],
            "season": v["plt/plt_id/plt_season"], "crop": v["plt/plt_id/plt_crop"], "plot_number": v["plt/plt_id/plt_plot_number"],
            "treatment": v["adm/adm_study_arm"], "rep": v["adm/adm_study_rep"], "unique_id": v["plt/plt_id/plt_unique_id"]})
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(next(iter(seen.values())).keys()))
        w.writeheader()
        w.writerows(sorted(seen.values(), key=lambda r: r["plot_id"]))
    return len(seen)


# ------------------------------------------------------------------ Kobo accounts

def grant_submit(session, dp, uid, user):
    """'Add submissions' on the project for `user`; already having it is fine."""
    url = f"{dp.KOBO_URL}/api/v2/assets/{uid}/permission-assignments/"
    perm = f"{dp.KOBO_URL}/api/v2/permissions/add_submissions/"
    have = session.get(url, timeout=60).json()
    if any(a["user"].rstrip("/").endswith("/" + user) and a["permission"] == perm for a in have):
        print(f"       {user} already has 'Add submissions' on {uid}")
        return
    dp.api(session, "POST", f"assets/{uid}/permission-assignments/", json={
        "user": f"{dp.KOBO_URL}/api/v2/users/{user}/", "permission": perm})
    print(f"       {user} can now submit to {uid}")


def send_records(requests, code, gen, uid, version, version_calc, submitter, submit_url, legacy, site_code, start,
                 with_audio, where, formhub_uuid=None):
    """Send the records of one form to `submit_url` (the OpenRosa /submission address) with `submitter`'s credentials."""
    ok, dup, audio_ok, audio_fail = 0, 0, 0, 0
    for n, (row, reps) in enumerate(gen, 1):
        if n < start:                      # --start N: resume a run that stopped at record N
            continue
        row, reps = to_trl(code, row, reps)
        # same record -> same instanceID on every run, so Kobo refuses a resent duplicate
        iid = "uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"{uid}/{code}/{row['legacy_submission_id']}/{row['legacy_index']}"))
        xml = submission_xml(uid, version, version_calc, row, reps, site_code, iid=iid, formhub_uuid=formhub_uuid)
        files = {"xml_submission_file": ("submission.xml", xml.encode(), "text/xml")}
        if with_audio and code == "PVM":
            for k, v in row.items():
                if k.endswith("_rec") and v and row.get(k + "_url"):
                    r = legacy.get(row[k + "_url"], timeout=120, allow_redirects=True)
                    if r.status_code == 200 and r.content:
                        files[v] = (v, r.content, "audio/mp4")
                        audio_ok += 1
                    else:
                        audio_fail += 1
        resp = None
        for attempt in range(1, 6):
            try:
                resp = submitter.post(submit_url, headers={"X-OpenRosa-Version": "1.0"}, timeout=300, files=files)
            except requests.RequestException as e:
                print(f"  {code} record {n}: {e.__class__.__name__}, retry {attempt}/5", flush=True)
                time.sleep(5 * attempt)
                continue
            if resp.status_code >= 500:
                print(f"  {code} record {n}: server {resp.status_code}, retry {attempt}/5", flush=True)
                time.sleep(5 * attempt)
                continue
            break
        if resp is not None and resp.status_code in (200, 202) and "duplicate" in resp.text.lower():
            dup += 1
            continue
        if resp is None or resp.status_code not in (201, 202):
            raise SystemExit(f"{code} record {n} ({row['legacy_submission_id']}/{row['legacy_index']}) -> "
                             f"{resp.status_code if resp is not None else 'no response'}: {(resp.text if resp is not None else '')[:500]}\n{ok} sent in this run; to resume after fixing, add --start {n}")
        ok += 1
        if ok % 100 == 0:
            print(f"  {code}: {ok} sent (up to record {n})", flush=True)
    extra = f" ({audio_ok} recordings attached, {audio_fail} failed)" if with_audio and code == "PVM" else ""
    dups = f", {dup} already on the server (skipped)" if dup else ""
    print(f"sent   {code} {ok} submissions{dups}{extra} -> {where}")


# ------------------------------------------------------------------ main

def main():
    args = sys.argv[1:]

    def opt(flag, n=1):
        if flag not in args:
            return None
        i = args.index(flag)
        return args[i + 1] if n == 1 else args[i + 1:i + 1 + n]

    data = opt("--data") or os.path.join(FORMS, "data")
    site = opt("--site", 2)
    only = opt("--only")
    steps = {only} if only else {"deploy", "media", "submit"}
    dry, update, with_audio, skip_tests = "--dry-run" in args, "--update" in args, "--with-audio" in args, "--skip-tests" in args
    collector = opt("--collector")
    plots_file = opt("--plots")
    start = int(opt("--start") or 1)
    use_version(opt("--ssv-version") or DEFAULT_SSV_VERSION)
    forms = {opt("--form").upper()} if opt("--form") else {"CAS", "PVM"}   # --form CAS|PVM: one form only
    if not forms <= {"CAS", "PVM"}:
        raise SystemExit("--form takes CAS or PVM")
    site_code = site[0] if site else None

    if dry:
        outdir = os.path.join(os.getcwd(), "deploy_out")
        for code, gen in (("CAS", cas_records(data)), ("PVM", pvam_records(data, skip_tests))):
            if code not in forms:
                continue
            d = os.path.join(outdir, code)
            os.makedirs(d, exist_ok=True)
            n = 0
            for i, (row, reps) in enumerate(gen, 1):
                row, reps = to_trl(code, row, reps)
                with open(os.path.join(d, f"{i:04}.xml"), "w") as f:
                    f.write(submission_xml(f"{code.lower()}_uid", "1", None, row, reps, site_code))
                n = i
            print(f"wrote  {code} {n} submissions -> {d}")
        return

    import requests
    import deploy_projects as dp
    import synth_submissions as ss

    collector_link = (opt("--collector-link") or os.environ.get("KOBO_COLLECTOR_URL") or "").rstrip("/")
    if collector_link:
        # An enumerator's own address: no Kobo account, no token. See the docstring.
        if steps != {"submit"}:
            raise SystemExit("--collector-link (a data collector's own address) only sends data: use --only submit")
        if len(forms) != 1:
            raise SystemExit("a data collector's address reaches one form: add --form CAS or --form PVM")
        code = next(iter(forms))
        uid, version, version_calc, formhub_uuid = ss.collector_xform(collector_link)
        if not formhub_uuid:
            raise SystemExit(f"the form behind {collector_link} has no <formhub><uuid>: a data collector's address cannot identify it")
        legacy = requests.Session()
        if os.environ.get("KOBO_LEGACY_TOKEN"):
            legacy.headers["Authorization"] = f"Token {os.environ['KOBO_LEGACY_TOKEN']}"
        gen = cas_records(data) if code == "CAS" else pvam_records(data, skip_tests)
        print(f"sending {code} as a data collector to form {uid} ({collector_link.split('/collector/')[0]})")
        send_records(requests, code, gen, uid, version, version_calc, requests.Session(), f"{collector_link}/submission",
                     legacy, site_code, start, with_audio, f"{dp.KOBO_URL}/#/forms/{uid}/data/table", formhub_uuid)
        return

    token, submit_token = os.environ.get("KOBO_TOKEN"), os.environ.get("KOBO_SUBMIT_TOKEN")
    if not token or ("submit" in steps and not submit_token):
        raise SystemExit("Set KOBO_TOKEN and KOBO_SUBMIT_TOKEN (and KOBO_URL for a server other than kf.kobotoolbox.org).")
    session = requests.Session()
    session.headers["Authorization"] = f"Token {token}"
    session.headers["Accept"] = "application/json"
    have = dp.existing_projects(session)
    V = f"v{SSV_VERSION}"
    if not collector and submit_token and "--no-collector" not in args:      # the account that submits needs "Add submissions" on new projects
        me = requests.get(f"{dp.KOBO_URL}/me/", headers={"Authorization": f"Token {submit_token}"}, timeout=60)
        if me.status_code == 200 and me.json().get("username"):
            collector = me.json()["username"]
            print(f"submitting account: {collector}")
            owner = session.get(f"{dp.KOBO_URL}/me/", timeout=60).json().get("username")
            if collector == owner:      # submitting as the owner, who already has every permission
                collector = None
    uids = {}

    for code, form, name, desc in (
            ("CAS", CAS_FORM, CAS_NAME, f"BioSSA Season 02 WB3 Cassava 2024 CAS1, rebuilt from the SSV {V} library blocks "
                                        "(one submission per plot visit; legacy season 2024-25 loaded by deploy_cas_pvam.py)."),
            ("PVM", PVAM_FORM, PVAM_NAME, "KII guide on pVAM consumption and aflatoxin/fumonisin exposure, Northern Nigeria, "
                                          f"rebuilt from the SSV {V} library blocks (one submission per interview).")):
        if code not in forms:
            continue
        path = patched_cas_form(site) if code == "CAS" else form
        if not os.path.exists(path):
            raise SystemExit(f"{code}: no form at {path} (there is none for SSV v{SSV_VERSION}; use --form CAS)")
        if "deploy" in steps:
            if name in have and not update:
                uids[code] = have[name][0]["uid"]
                print(f"skip   {code}: '{name}' exists -> {dp.KOBO_URL}/#/forms/{uids[code]}/summary (use --update)")
            elif name in have:
                uid = have[name][0]["uid"]
                dp.import_form(session, path, name, into=uid)
                dp.api(session, "PATCH", f"assets/{uid}/", json={"name": name})
                version = dp.api(session, "GET", f"assets/{uid}/")["version_id"]
                dp.api(session, "PATCH", f"assets/{uid}/deployment/", json={"active": True, "version_id": version})
                uids[code] = uid
                print(f"updated {code}: {dp.KOBO_URL}/#/forms/{uid}/summary")
            else:
                uid = dp.import_form(session, path, name)
                country = {"label": "Nigeria", "value": "NGA"}
                dp.api(session, "PATCH", f"assets/{uid}/", json={"name": name, "settings": {
                    "description": desc, "country": [country]}})   # sector: set in the web UI (Kobo has no "Agriculture" sector)
                dp.api(session, "POST", f"assets/{uid}/deployment/", json={"active": True})
                uids[code] = uid
                print(f"deployed {code}: {dp.KOBO_URL}/#/forms/{uid}/summary")
            for user in [c for c in (collector or "").split(",") if c]:
                grant_submit(session, dp, uids[code], user)
        elif name in have:
            uids[code] = have[name][0]["uid"]
        else:
            raise SystemExit(f"{code}: project '{name}' not found; run the deploy step first")

    if "media" in steps and "CAS" in forms:
        tmp = os.path.join(tempfile.mkdtemp(), "plots.csv")
        if plots_file:                                  # a register supplied by hand (e.g. the 2-plot sample)
            shutil.copy(plots_file, tmp)
            n = sum(1 for _ in open(tmp)) - 1
        elif os.path.exists(os.path.join(data, "cas_visits.csv")):
            n = plots_csv(data, tmp)
        else:
            raise SystemExit(f"media: no migrated data in {data}; unzip it there or pass --plots path/to/plots.csv")
        with open(tmp, "rb") as f:
            resp = session.post(f"{dp.KOBO_URL}/api/v2/assets/{uids['CAS']}/files/", timeout=120,
                                data={"file_type": "form_media", "description": "plot register (from the legacy season)",
                                      "metadata": '{"filename": "plots.csv"}'},
                                files={"content": ("plots.csv", f, "text/csv")})
        if resp.status_code >= 400:
            raise SystemExit(f"media upload -> {resp.status_code}: {resp.text[:300]}")
        version = dp.api(session, "GET", f"assets/{uids['CAS']}/")["version_id"]
        dp.api(session, "PATCH", f"assets/{uids['CAS']}/deployment/", json={"active": True, "version_id": version})
        print(f"media  CAS: plots.csv with {n} plots attached and redeployed")

    if "submit" in steps:
        submitter = requests.Session()
        submitter.headers["Authorization"] = f"Token {submit_token}"
        legacy = requests.Session()
        legacy.headers["Authorization"] = f"Token {os.environ.get('KOBO_LEGACY_TOKEN', token)}"
        for code, gen in (("CAS", cas_records(data)), ("PVM", pvam_records(data, skip_tests))):
            if code not in forms:
                continue
            uid = uids[code]
            version, version_calc = ss.fetch_xform(session, uid)
            send_records(requests, code, gen, uid, version, version_calc, submitter, f"{ss.KC_URL}/submission", legacy,
                         site_code, start, with_audio, f"{dp.KOBO_URL}/#/forms/{uid}/data/table")


if __name__ == "__main__":
    main()

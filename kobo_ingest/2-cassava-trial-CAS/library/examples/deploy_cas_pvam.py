#!/usr/bin/env python3
"""Deploy the two SSV v1.2 forms (cas_from_blocks.xlsx, pvam_from_blocks.xlsx)
to a KoboToolbox server and load the migrated legacy records into them.

Reuses deploy_projects.py (import + deploy) and synth_submissions.py (form
version lookup, OpenRosa submission) from this folder. Run from
library/examples/:

    # from kobo_ingest/, with KOBO_URL and KOBO_MANAGER_TOKEN in kobo_ingest/.env:
    ./run.sh 2-cassava-trial-CAS/library/examples/deploy_cas_pvam.py --v13 --form CAS --site ibadan "IITA Ibadan" --collector ENUMERATOR_USERNAME

Two scripts, two accounts: this one deploys the FORMS with the Data Manager's token (KOBO_MANAGER_TOKEN);
submit_cas_pvam.py loads the SUBMISSIONS with an enumerator's token (KOBO_SUBMIT_TOKEN).

--form CAS (or PVM) limits every step to one form. --v13 uses the forms rebuilt from the
SSV v1.3 blocks (cas_from_blocks_v13.xlsx, pvam_from_blocks_v13.xlsx; projects named '... (SSV v1.3)')
and maps the migrated CAS columns from plt/... to trl/.... --plots FILE attaches that plots.csv in
the media step instead of building it from the migrated data.

Steps (each can be run alone with --only deploy|media; the submit step lives in submit_cas_pvam.py):
  deploy   create and deploy the two projects (skipped if they exist; --update
           re-imports into the existing project). --site CODE "Label" replaces
           the placeholder trial-site list of the cassava form with one site
           and stamps it on every record; the treatment list is replaced with
           the codes found in the data (C1, C2, CF, S1-S7).
  media    attach plots.csv, built from the migrated records, to the cassava
           project (the register lookup in the form reads it).
  submit   (submit_cas_pvam.py) send one submission per plot visit (1,820) and per interview (19,
           or 14 with --skip-tests), repeats included. --with-audio downloads
           each interview's recordings from the legacy project with the owner
           token and attaches them (set --legacy-token if a different account
           owns it). Kobo cannot backdate _submission_time; the interview date
           is in start/end/today and adm_date.
  --dry-run writes the XML to ./deploy_out/ instead of sending.

Needs: requests, openpyxl. Kobo refuses submissions from a superuser, so the
submit token must belong to a regular account with "Add submissions" on both
projects. Deploy grants it to --collector USER[,USER...]; without --collector it
grants it to the owner of KOBO_SUBMIT_TOKEN when that is set (--no-collector: grant nobody).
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
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))   # deploy_projects.py, synth_submissions.py live in library/

CAS_FORM, PVAM_FORM = "cas_from_blocks.xlsx", "pvam_from_blocks.xlsx"
CAS_NAME = "BioSSA Season 02 WB3 Cassava 2024 CAS1 (SSV)"
PVAM_NAME = "pVAM KII guide, Northern Nigeria (SSV)"
TREATMENTS = [("C1", "C1"), ("C2", "C2"), ("CF", "CF")] + [(f"S{i}", f"S{i}") for i in range(1, 8)]
CAS_REPEATS = {  # repeat path in the form -> (csv file, columns)
    "plt/plt_per_plant/plt_plants": ("cas_plants.csv", ["plant_no", "plant_height_cm", "plant_stems_n", "plant_leaves_n"]),
    "plt/plt_hv/plt_hv_fractions": ("cas_harvest_fractions.csv", ["hv_fraction", "hv_count", "hv_mass", "hv_mass_unit", "hv_sample_mass_g"]),
}
SKIP_COLS = {"legacy_submission_id", "legacy_index", "legacy_test_record"}

# --v13: deploy the forms rebuilt from the SSV v1.3 blocks (build_cas_form_v13.py, build_pvam_form_v13.py)
V13 = {"CAS_FORM": "cas_from_blocks_v13.xlsx", "PVAM_FORM": "pvam_from_blocks_v13.xlsx",
       "CAS_NAME": "BioSSA Season 02 WB3 Cassava 2024 CAS1 (SSV v1.3)",
       "PVAM_NAME": "pVAM KII guide, Northern Nigeria (SSV v1.3)"}
USE_V13 = False


def v13_path(k):
    """A v1.2 CAS path (plt/...) -> its v1.3 path (trl/...); other paths unchanged."""
    if k == "plt/plt_stand":
        return "trl/plt_stand"
    if k.startswith("plt/"):
        return "trl/" + k[4:].replace("plt_", "trl_")
    return k


def to_v13(code, row, reps):
    row = {v13_path(k): v for k, v in row.items()}
    reps = {v13_path(p): insts for p, insts in reps.items()}
    row["adm/adm_ssv_version"] = "1.3"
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


def submission_xml(uid, version, version_calc, row, repeats, site=None, iid=None):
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
            f'id="{uid}" version="{escape(version)}"><formhub><uuid/></formhub>{tree.render()}{ver}'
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
    wb = load_workbook(os.path.join(HERE, CAS_FORM))
    ws = wb["choices"]
    rows = [list(r) for r in ws.iter_rows(min_row=2, values_only=True)]
    keep = [r for r in rows if r[0] not in ("arm", "adm1" if site else None)]
    keep += [["arm", code, label, "", "", ""] for code, label in TREATMENTS]
    if site:
        keep.append(["adm1", site[0], site[1], "", "", ""])
    ws.delete_rows(2, ws.max_row)
    for r in keep:
        ws.append(r)
    path = os.path.join(tempfile.mkdtemp(), CAS_FORM)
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

def whoami(token):
    import requests
    import deploy_projects as dp
    r = requests.get(f"{dp.KOBO_URL}/me/", headers={"Authorization": f"Token {token}", "Accept": "application/json"}, timeout=60)
    if r.status_code != 200 or not r.json().get("username"):
        raise SystemExit(f"KOBO_SUBMIT_TOKEN was not accepted by {dp.KOBO_URL}/me/ (HTTP {r.status_code})")
    return r.json()["username"]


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


# ------------------------------------------------------------------ main

def main(mode="deploy"):
    """mode 'deploy': forms (deploy, media) with the manager's token; 'submit': submissions with an enumerator's."""
    args = sys.argv[1:]

    def opt(flag, n=1):
        if flag not in args:
            return None
        i = args.index(flag)
        return args[i + 1] if n == 1 else args[i + 1:i + 1 + n]

    data = opt("--data") or os.path.join(HERE, "revised_questionnaires_cas_pvam", "legacy_migration", "out")
    site = opt("--site", 2)
    only = opt("--only")
    allowed = {"deploy", "media"} if mode == "deploy" else {"submit"}
    if only and only not in allowed:
        raise SystemExit(f"--only {only}: not a step of this script"
                         + (" (submissions are loaded by submit_cas_pvam.py)" if only == "submit" else ""))
    steps = {only} if only else allowed
    dry, update, with_audio, skip_tests = "--dry-run" in args, "--update" in args, "--with-audio" in args, "--skip-tests" in args
    collector = [c for c in (opt("--collector") or "").split(",") if c]
    plots_file = opt("--plots")
    start = int(opt("--start") or 1)
    global CAS_FORM, PVAM_FORM, CAS_NAME, PVAM_NAME, USE_V13
    if "--v13" in args:
        USE_V13 = True
        CAS_FORM, PVAM_FORM, CAS_NAME, PVAM_NAME = V13["CAS_FORM"], V13["PVAM_FORM"], V13["CAS_NAME"], V13["PVAM_NAME"]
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
                if USE_V13:
                    row, reps = to_v13(code, row, reps)
                with open(os.path.join(d, f"{i:04}.xml"), "w") as f:
                    f.write(submission_xml(f"{code.lower()}_uid", "1", None, row, reps, site_code))
                n = i
            print(f"wrote  {code} {n} submissions -> {d}")
        return

    import requests
    import deploy_projects as dp
    import synth_submissions as ss

    manager_token = os.environ.get("KOBO_MANAGER_TOKEN")
    enum_token = os.environ.get("KOBO_SUBMIT_TOKEN")
    if mode == "deploy":
        if not manager_token:
            raise SystemExit("Set KOBO_MANAGER_TOKEN, the Data Manager's API token (and KOBO_URL for a server other than kf.kobotoolbox.org).")
        token = manager_token
        if not collector and enum_token and "deploy" in steps and "--no-collector" not in args:
            collector = [whoami(enum_token)]
            print(f"collector: {collector[0]} (owner of KOBO_SUBMIT_TOKEN) will get 'Add submissions'")
    else:                                            # submit: an enumerator, or --as manager
        as_manager = opt("--as") == "manager"
        token = manager_token if as_manager else enum_token
        if not token:
            raise SystemExit("Set " + ("KOBO_MANAGER_TOKEN" if as_manager else "KOBO_SUBMIT_TOKEN, an enumerator's API token (or use --as manager)")
                             + " (and KOBO_URL for a server other than kf.kobotoolbox.org).")
        who = requests.get(f"{dp.KOBO_URL}/me/", headers={"Authorization": f"Token {token}", "Accept": "application/json"}, timeout=60)
        who = who.json() if who.status_code == 200 else {}
        if who.get("is_superuser"):
            raise SystemExit(f"{who.get('username')} is a Kobo superuser, and Kobo refuses a superuser's submissions. Use an enumerator, "
                             "or for a Data Manager remove the platform permission formbuilder:all-forms (Identity & Access -> user -> removed permissions).")
        print(f"submitting as {who.get('username', '?')}")
    submit_token = token
    session = requests.Session()
    session.headers["Authorization"] = f"Token {token}"
    session.headers["Accept"] = "application/json"
    have = dp.existing_projects(session)
    V = "v1.3" if USE_V13 else "v1.2"
    uids = {}

    for code, form, name, desc in (
            ("CAS", CAS_FORM, CAS_NAME, f"BioSSA Season 02 WB3 Cassava 2024 CAS1, rebuilt from the SSV {V} library blocks "
                                        "(one submission per plot visit; legacy season 2024-25 loaded by deploy_cas_pvam.py)."),
            ("PVM", PVAM_FORM, PVAM_NAME, "KII guide on pVAM consumption and aflatoxin/fumonisin exposure, Northern Nigeria, "
                                          f"rebuilt from the SSV {V} library blocks (one submission per interview).")):
        if code not in forms:
            continue
        path = patched_cas_form(site) if code == "CAS" else os.path.join(HERE, form)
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
            for user in collector:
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
        legacy.headers["Authorization"] = f"Token {os.environ.get('KOBO_LEGACY_TOKEN') or os.environ.get('KOBO_TOKEN') or token}"
        for code, gen in (("CAS", cas_records(data)), ("PVM", pvam_records(data, skip_tests))):
            if code not in forms:
                continue
            uid = uids[code]
            version, version_calc = ss.fetch_xform(session, uid)
            ok, dup, audio_ok, audio_fail = 0, 0, 0, 0
            for n, (row, reps) in enumerate(gen, 1):
                if n < start:                      # --start N: resume a run that stopped at record N
                    continue
                if USE_V13:
                    row, reps = to_v13(code, row, reps)
                # same record -> same instanceID on every run, so Kobo refuses a resent duplicate
                iid = "uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"{uid}/{code}/{row['legacy_submission_id']}/{row['legacy_index']}"))
                xml = submission_xml(uid, version, version_calc, row, reps, site_code, iid=iid)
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
                        resp = submitter.post(f"{ss.KC_URL}/submission", headers={"X-OpenRosa-Version": "1.0"}, timeout=300, files=files)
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
            print(f"sent   {code} {ok} submissions{dups}{extra} -> {dp.KOBO_URL}/#/forms/{uid}/data/table")


if __name__ == "__main__":
    main()

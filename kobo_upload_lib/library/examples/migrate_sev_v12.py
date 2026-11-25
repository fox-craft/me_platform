#!/usr/bin/env python3
"""Migrate the AID-I / RUNRES scaling-event records into the SSV v1.2 event structure.

The three Kobo projects ("AID-I GLR (Burundi)", "AID-I Mozambique", "RUNRES Phase II
(Rwanda) - scaling events") hold one submission per PARTICIPANT, with the event's
details repeated on each, and answer LABELS rather than codes. The v1.2 scaling-event
report (forms/scaling-events-SEV/v1.2/sev_from_blocks.xlsx) holds one submission per EVENT, with the
participants as instances of evt/evt_participants and SSV codes.

This script:
  1. groups the source rows into events: same project, partner, event type, start and
     end date, location (admin 1-2, town, venue), title, delivery, focus, innovation
     and crop;
  2. checks that every event-level field is the same on all rows of an event;
  3. recodes labels to SSV v1.2 codes (age bands onto S39, readiness onto S40);
  4. checks every code against the v1.2 form's choice lists and every path against
     the form's questions;
  5. writes Kobo-style JSON submissions plus CSVs and an issues log.

Decisions recorded in the issues log (24 Nov 2026):
  * IITA's partner type 'NGO' is recoded to 'cgiar' (IITA is a CGIAR centre).
  * evt_list_consent is left blank: the consent status of the source lists is unknown.
  * Names, phones, GPS and contact points were masked in the source and are absent, so
    rsp_program_id is blank and participants cannot be deduplicated across events.
  * The event's start date is used as the record date ('today' metadata), so the
    warehouse dates each event by when it happened.

Usage:
  python3 migrate_sev_v12.py SOURCE.json FORM.xlsx OUT_DIR
  e.g. python3 migrate_sev_v12.py ../../forms/scaling-events-SEV/data/kobo_export_2026-11-24.json \
           ../../forms/scaling-events-SEV/v1.2/sev_from_blocks.xlsx ../../forms/scaling-events-SEV/data
"""
import csv
import hashlib
import json
import os
import sys
from collections import OrderedDict

from openpyxl import load_workbook

VERSION = "1.2.1"
# Block 27 PRG: the KPI, program and project every event is counted under (codes of the platform). A PILOT proposal that
# M&E must confirm; the cascade lists in vocabulary/v1.2/prg_options/ must link them (kpi -> program -> project).
PRG_BY_PROJECT = {   # evt_project -> (prg_kpi, prg_program, prg_project)
    "aid_i_glr": ("PR12", "SEED", "aid_i_glr"),    # cassava seed distributed through scaling partners
    "aid_i_moz": ("PR6", "SEED", "aid_i_moz"),     # maize seed demonstration field: farmers reached with an innovation
    "runres_ii": ("PR14", "VCMA", "runres_ii"),    # review meeting with the HQCP feed partners
}

# ------------------------------------------------------------------ recodes --
RECODE = {
    "project": {"AID-I GLR": "aid_i_glr",
                "IITA Accelerated Innovation  Delivery Initiative (AID-I) for Mozambique": "aid_i_moz",
                "City Regions Food Systems, RUNRES (The rural-urban nexus: Establishing a nutrient loop to improve "
                "city region food system resilience) Phase II": "runres_ii"},
    "classification": {"Scaling/Piloting Event": "scaling_piloting"},
    "event_data": {"Input Distribution": "input_distribution", "Demonstration field": "demonstration_field",
                   "Stakeholder meetings (e.g service provider, trader, researcher, Meeting with policy makers, lobbying)":
                       "stakeholder_meeting"},
    "partner": {"Confederation des Associations des Producteurs Agricoles pour le Developpement": "capad",
                "Instituto de Investigacao Agraria de Mocambique": "iiam",
                "International Institute of Tropical Agriculture": "iita"},
    "partnertype": {"Non Governmental Organisation (NGO)": "ngo", "Government (Other than NARS)": "government"},
    "country": {"Burundi": "bdi", "Mozambique": "moz", "Rwanda": "rwa"},
    "admin_1": {"Ruyigi": "ruyigi", "Zambezia": "zambezia", "Kigali": "kigali"},
    "admin_2": {"Gasabo": "gasabo"},
    "delivery_method": {"In-Person": "in_person", "Blended (In-person and Virtual)": "blended"},
    "Eventfocus": {"None (Event does not cover content nor tool)": "none", "Advisory Recommendation": "advisory_recommendation"},
    "format": {"Power Point Presentation": "presentation", "Paper based (leaflet, flyer, manual, brochure, papers)": "paper"},
    "innovation": {"Seed": "seed", "High-Quality Cassava Peel Flour (HQCPF) for animal feed": "hqcpf_feed"},
    "innovation_type": {"Technological Innovation": "technological", "Capacity Development Innovation": "capacity_development"},
    "crop": {"Cassava": "cassava", "Maize": "maize", "Non_Crop_Based": "not_crop"},
    "variety": {"Existing": "existing", "New": "new"},
    "genderRE": {"Female": "female", "Male": "male"},
    "participant_age": {"15-24": "1", "25-34": "2", "35-44": "3", "45-54": "4", "55-64": "5", "65+": "6"},
}
# partner type is a property of the partner: these override the typed value
PARTNER_TYPE_FROM_REGISTER = {"iita": ("cgiar", "IITA is a CGIAR centre; the source recorded it as an NGO")}

# event-level source fields: identical on every row of one event
EVENT_KEY = ["project", "partner", "event_data", "startdate", "enddate", "country", "admin_1", "admin_2", "city",
             "venue", "title", "delivery_method", "Eventfocus", "innovation", "crop"]
EVENT_FIELDS = EVENT_KEY + ["classification", "partnertype", "format", "innovation_type", "innovation_readiness",
                            "variety", "varietyname"]
PARTICIPANT_FIELDS = ["genderRE", "participant_age", "participant_organization", "participant_title"]

# v1.2 path -> (source field, kind); kind: code (recode), text, int, date
EVENT_MAP = OrderedDict([
    ("evt/evt_project", ("project", "code")),
    ("evt/evt_class", ("classification", "code")),
    ("evt/evt_type", ("event_data", "code")),
    ("evt/evt_title", ("title", "text")),
    ("evt/evt_start", ("startdate", "date")),
    ("evt/evt_end", ("enddate", "date")),
    ("evt/evt_delivery", ("delivery_method", "code")),
    ("evt/evt_focus", ("Eventfocus", "code")),
    ("evt/evt_org/evt_partner", ("partner", "code")),
    ("evt/evt_org/evt_partner_type", ("partnertype", "code")),
    ("evt/evt_loc/evt_country", ("country", "code")),
    ("evt/evt_loc/evt_adm1", ("admin_1", "code")),
    ("evt/evt_loc/evt_adm2", ("admin_2", "code")),
    ("evt/evt_loc/evt_place", ("city", "text")),
    ("evt/evt_loc/evt_venue", ("venue", "text")),
    ("evt/evt_content/evt_materials", ("format", "code")),
    ("inv/inv_name", ("innovation", "code")),
    ("inv/inv_type", ("innovation_type", "code")),
    ("inv/inv_readiness", ("innovation_readiness", "int")),
    ("inv/inv_crop", ("crop", "code")),
    ("inv/inv_variety_status", ("variety", "code")),
    ("inv/inv_variety_name", ("varietyname", "text")),
])
PART = "evt/evt_participants"
PART_MAP = OrderedDict([
    (f"{PART}/rsp_sex", ("genderRE", "code")),
    (f"{PART}/rsp_age_band", ("participant_age", "code")),
    (f"{PART}/pro_org_name", ("participant_organization", "text")),
    (f"{PART}/pro_job_title", ("participant_title", "text")),
])
NOT_IN_SOURCE = ["evt/evt_org/evt_collab", "evt/evt_loc/evt_gps_source", "evt/evt_part/evt_attendance_n",
                 "evt/evt_part/evt_list_consent", "inv/inv_contact", f"{PART}/rsp_name", f"{PART}/rsp_phone1",
                 f"{PART}/rsp_program_id", "adm/adm_enum_id", "adm/adm_date"]


# --------------------------------------------------------------- the form ----
def read_form(path):
    """question path -> list name (select) or '' ; list name -> set of codes"""
    wb = load_workbook(path)
    ws = wb["survey"]
    head = [c.value for c in ws[1]]
    stack, paths = [], {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(head, row))
        t, name = str(d.get("type") or "").strip(), str(d.get("name") or "").strip()
        b = t.split()[0] if t else ""
        if b in ("begin_group", "begin_repeat"):
            stack.append(name)
            continue
        if b in ("end_group", "end_repeat"):
            stack.pop()
            continue
        if name:
            paths["/".join(stack + [name])] = t.split()[1] if b in ("select_one", "select_multiple") else ""
    lists = {}
    for row in wb["choices"].iter_rows(min_row=2, values_only=True):
        if row[0]:
            lists.setdefault(str(row[0]), set()).add(str(row[1]))
    return paths, lists


# ----------------------------------------------------------------- helpers ----
class Log:
    def __init__(self):
        self.rows = []

    def add(self, level, scope, field, issue, action):
        self.rows.append({"level": level, "scope": scope, "field": field, "issue": issue, "action": action})


def convert(field, value, kind, scope, log):
    if value in (None, ""):
        return None
    if kind == "code":
        table = RECODE[field]
        if value not in table:
            log.add("error", scope, field, f"no SSV code for source label '{value}'", "add it to RECODE or to the list")
            return None
        return table[value]
    if kind == "int":
        return str(int(value))
    return str(value).strip()


def event_id(key_values):
    return "EVT-" + hashlib.sha1("|".join(str(v) for v in key_values).encode()).hexdigest()[:8]


# -------------------------------------------------------------------- main ----
def main(src, form, out):
    data = json.load(open(src, encoding="utf-8"))
    recs = data["records"]
    paths, lists = read_form(form)
    log = Log()

    # 1. group into events (source order kept)
    events = OrderedDict()
    for r in recs:
        key = tuple(r.get(f) for f in EVENT_KEY)
        events.setdefault(key, []).append(r)

    submissions, ev_rows, part_rows = [], [], []
    for key, rows in events.items():
        eid = event_id(key)
        first = rows[0]
        scope = f"{eid} ({first.get('source_project')}, {first.get('startdate')})"
        # 2. event-level consistency
        for f in EVENT_FIELDS:
            vals = {r.get(f) for r in rows}
            if len(vals) > 1:
                log.add("error", scope, f, f"differs across the event's rows: {sorted(map(str, vals))}",
                        "resolve in the source before migrating; the first row's value is used")
        # 3. recode
        sub = OrderedDict([
            ("today", first.get("startdate")),
            ("ssv_exempt", "adm_adm1 adm_consent"),
            ("adm/adm_mode", "event_report"),
            ("adm/adm_ssv_version", VERSION),
            ("evt/evt_id", eid),
        ])
        for path, (f, kind) in EVENT_MAP.items():
            v = convert(f, first.get(f), kind, scope, log)
            if v is not None:
                sub[path] = v
        prg = PRG_BY_PROJECT.get(sub.get("evt/evt_project"))
        if prg:
            for name, value in zip(("prg_kpi", "prg_program", "prg_project"), prg):
                sub[f"prg/{name}"] = value
        else:
            log.add("error", scope, "prg", f"no KPI/program/project for project '{sub.get('evt/evt_project')}'",
                    "add it to PRG_BY_PROJECT")
        p = sub.get("evt/evt_org/evt_partner")
        if p in PARTNER_TYPE_FROM_REGISTER:
            new, why = PARTNER_TYPE_FROM_REGISTER[p]
            if sub.get("evt/evt_org/evt_partner_type") != new:
                log.add("recode", scope, "evt_partner_type",
                        f"source '{first.get('partnertype')}' -> {new}: {why}", "recoded")
                sub["evt/evt_org/evt_partner_type"] = new
        sub["evt/evt_part/evt_listed_n"] = str(len(rows))
        participants = []
        for i, r in enumerate(rows, 1):
            inst = OrderedDict()
            for path, (f, kind) in PART_MAP.items():
                v = convert(f, r.get(f), kind, f"{scope} participant {i}", log)
                if v is not None:
                    inst[path] = v
            participants.append(inst)
            part_rows.append({"evt_id": eid, "repeat_index": i, "source_project": r.get("source_project"),
                              "source_id": r.get("_id"),
                              **{path.split("/")[-1]: inst.get(path, "") for path in PART_MAP}})
        sub[PART] = participants
        submissions.append(sub)
        ev_rows.append({"evt_id": eid, "source_project": first.get("source_project"), "participants": len(rows),
                        "source_ids": " ".join(str(r.get("_id")) for r in rows),
                        **{path.split("/")[-1]: sub.get(path, "") for path in EVENT_MAP},
                        "evt_partner_type": sub.get("evt/evt_org/evt_partner_type", "")})

    # 4. check codes and paths against the form
    for sub in submissions:
        sid = sub["evt/evt_id"]
        items = [(k, v) for k, v in sub.items() if k != PART] + [(k, v) for inst in sub[PART] for k, v in inst.items()]
        for path, v in items:
            if path in ("today", "ssv_exempt"):
                continue
            if path not in paths:
                log.add("error", sid, path, "path is not a question in the v1.2 form", "fix EVENT_MAP / PART_MAP")
                continue
            lst = paths[path]
            if lst:
                for code in str(v).split():
                    if code not in lists.get(lst, set()):
                        log.add("error", sid, path, f"code '{code}' is not in list '{lst}'", "add it to the form's list")

    # 5. what the source cannot supply
    n_p = len(part_rows)
    log.add("gap", "all", "evt_list_consent", "consent status of the source participant lists is unknown",
            "left blank; editing these submissions in the web form would hide the participants (the repeat "
            "is shown only when consent = yes), so correct them through the API or re-migrate")
    log.add("gap", "all", "rsp_program_id / rsp_name / rsp_phone1",
            f"masked in the source; {n_p} participations cannot be deduplicated into distinct people",
            "left blank; report participant counts as participations for this batch")
    log.add("gap", "all", "evt_gps / inv_contact / evt_collab", "masked or not collected in the source", "left blank")
    log.add("gap", "all", "evt_attendance_n", "total attendance not collected in the source", "left blank")
    log.add("gap", "all", "adm_date / adm_enum_id", "reporting date and reporter not in the export",
            "left blank; record date ('today') set to the event start date")
    log.add("assumption", "all", "event grouping",
            "source rows with the same project, partner, type, dates, location, title, delivery, focus, "
            "innovation and crop are one event", f"{len(recs)} rows -> {len(submissions)} events")
    log.add("assumption", "all", "evt_id",
            "legacy events get a deterministic ID (EVT- + 8 hex of a hash of the grouping key)",
            "re-running the migration gives the same IDs")

    os.makedirs(out, exist_ok=True)
    json.dump(submissions, open(os.path.join(out, "sev_submissions.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for name, rows in (("sev_events.csv", ev_rows), ("sev_participants.csv", part_rows),
                       ("sev_issues.csv", log.rows)):
        with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    errors = [x for x in log.rows if x["level"] == "error"]
    print(f"{len(recs)} source rows -> {len(submissions)} events, {n_p} participants; "
          f"{len(errors)} errors, {len(log.rows) - len(errors)} notes -> {out}")
    for e in errors:
        print("  ERROR", e["scope"], e["field"], e["issue"])
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__.split("Usage:")[1])
    sys.exit(main(*sys.argv[1:]))

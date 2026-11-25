#!/usr/bin/env python3
"""
submit_test_data.py — generate randomized test submissions for the three-form
standardization test suite and POST them to KoboToolbox through the OpenRosa
submission endpoint (the same channel Enketo uses).

Forms (deploy the matching XLSForms first):
  t  ssv_template_test     the level-1 single test form (all modules incl.
                           the net_alters repeat group)
  a  ssv_tpl_a_adoption    tool-adoption follow-up; carries use_voice_notes,
                           a new concept deliberately NOT in the crosswalk
  b  ssv_tpl_b_baseline    baseline household; frm_livestock repeat group;
                           PLANTED DEFECT: 'use_frequency' (wrong name for
                           the canonical use_freq), deliberately unmapped
  c  ssv_tpl_c_monitoring  agent monitoring; consent-waived administrative
                           mode; sex-disaggregated counts with total = m + f
'--form all' covers the three-form exercise (a+b+c); 't' is always explicit.

Edge cases exercised on purpose: refused consent (~10% in a/b), reserved
codes -98/-99, select_multiple answers, skip logic, 0-3 repeat instances.

Configuration (environment):
  KOBO_KC_URL   OpenRosa server, default https://kf.kobotoolbox.org
                (EU: https://eu.kobotoolbox.org). On kobotoolbox.org the
                OpenRosa /submission endpoint now lives on the main (kf)
                domain — the legacy kc endpoints return 410 Gone. Older
                self-hosted servers may still need their kc domain here.
  KOBO_TOKEN    API token (same as kobo_sync.py)
  KOBO_ASSET_T / KOBO_ASSET_A / KOBO_ASSET_B / KOBO_ASSET_C
                the deployed asset UID per form (aXXXX..., from the form URL).
                REQUIRED on hosted KoboToolbox: KPI-deployed forms are
                registered under the asset UID, not the XLSForm form_id, so
                submissions must carry the UID as their form identifier.
                (Self-hosted legacy KoBoCAT servers match the form_id; leave
                these unset there.)
  FORM_VERSION  optional override; defaults to 2026100501 for all four forms —
                must match the deployed settings version

Usage:
  python3 submit_test_data.py --form t -n 10     # level-1 single test form
  python3 submit_test_data.py                    # 10 per form, TPL a+b+c
  python3 submit_test_data.py --form b -n 30     # 30 records for TPL-B only
  python3 submit_test_data.py --dry-run --form t # print one XML, submit nothing

Dependencies: requests
"""
import argparse
import os
import random
import sys
import uuid
from xml.sax.saxutils import escape

import requests

KC_URL = os.environ.get("KOBO_KC_URL", "https://kf.kobotoolbox.org").rstrip("/")
TOKEN = os.environ.get("KOBO_TOKEN")
FORM_VERSION_OVERRIDE = os.environ.get("FORM_VERSION")  # optional, applies to all forms

FIRST = ["Claudine", "Jean Bosco", "Odette", "Emmanuel", "Francine",
         "Theoneste", "Immaculee", "Felicien", "Vestine", "Innocent"]
LAST = ["Mukamana", "Habimana", "Uwimana", "Niyonzima", "Mukandayisenga",
        "Nsengiyumva", "Uwera", "Bizimana"]
DISTRICTS = {"north": ["musanze", "burera"], "south": ["huye", "nyanza"]}
NONUSE = ["no_smartphone", "airtime_cost", "no_skill"]
PRACTICES = ["debudding", "tool_disinfection", "clean_material"]
CROPS = ["banana", "coffee", "beans", "maize", "cassava"]
SPECIES = ["cattle", "goats", "sheep", "pigs", "poultry", "rabbits"]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"]
ACTIONS = ["retrain", "free_storage", "update_app", "escalate", "follow_up_visit"]


def pick_multi(options, k_max=None):
    return " ".join(random.sample(options, random.randint(1, k_max or len(options))))


def maybe_code(value, p=0.15):
    return str(random.choice([-98, -99])) if random.random() < p else str(value)


def adm_block(consented=True):
    adm1 = random.choice(list(DISTRICTS))
    d = {
        "adm/adm_enum_id": f"enum_{random.randint(1, 3):02d}",
        "adm/adm_consent": "yes" if consented else "no",
        "adm/adm_mode": random.choice(["in_person", "phone"]),
        "adm/adm_adm1": adm1,
        "adm/adm_adm2": random.choice(DISTRICTS[adm1]),
        "adm/adm_study_arm": random.choice(["control", "intervention"]),
    }
    return d


def rsp_block(roster=False, educ=False):
    d = {
        "rsp/rsp_program_id": f"FP-{random.randint(1, 200):04d}",
        "rsp/rsp_sex": random.choice(["female", "male"]),
        "rsp/rsp_age": maybe_code(random.randint(18, 75)),
        "rsp/rsp_role": random.choice(["farmer", "farmer_promoter"]),
    }
    if roster:
        d["rsp/rsp_roster_id"] = f"R-{random.randint(1, 999):04d}"
    if educ:
        d["rsp/rsp_educ_years"] = maybe_code(random.randint(0, 16), p=0.25)
    return d


# ------------------------------------------------------------------ Form A --
def gen_a() -> dict:
    if random.random() < 0.1:
        rec = adm_block(consented=False)
        rec["cls/cls_enum_comment"] = "Declined after introduction."
        return rec
    rec = adm_block()
    rec.update(rsp_block())
    freq = random.choice(["0", "1", "2", "4", "5", "7"])
    rec.update({
        "use/use_ever_own": random.choice(["yes", "no"]),
        "use/use_freq": freq,
        "use/use_voice_notes": random.choice(["yes", "no"]),   # unmapped new concept
        "per/per_useful_ext": str(random.randint(0, 5)),
        "per/per_ease": str(random.randint(1, 4)),
        "out/out_impact_production": str(random.randint(0, 5)),
        "out/out_practice_prevent": pick_multi(PRACTICES),
        "cmp/cmp_prefer_by_purpose": random.choice(["app", "chatbot", "helpline"]),
        "cls/cls_enum_comment": random.choice(["OK.", "Some interruptions.", ""]),
    })
    if freq in ("0", "1", "2"):
        rec["use/use_nonuse_reason"] = pick_multi(NONUSE)
    return rec


# ------------------------------------------------------------------ Form B --
def gen_b() -> dict:
    if random.random() < 0.1:
        rec = adm_block(consented=False)
        rec["cls/cls_enum_comment"] = "Declined after introduction."
        return rec
    rec = adm_block()
    rec.update(rsp_block(roster=True, educ=True))
    n_lvstk = random.randint(0, 3)
    rec.update({
        "hhd/hhd_head": random.choice(["yes", "no"]),
        "hhd/hhd_size": str(random.randint(1, 12)),
        "frm/frm_land_cultivated": maybe_code(round(random.uniform(0.1, 6.0), 2)),
        "frm/frm_crops": pick_multi(CROPS, 3),
        "frm/frm_livestock_n": str(n_lvstk),
        "fsn/fsn_hunger_months": pick_multi(MONTHS, 4) if random.random() < 0.7 else "none",
        "eco/eco_rev_product_12m": maybe_code(random.randrange(0, 500001, 500)),
        "eco/eco_share_ag_12m": random.choice(["0", "1", "2", "3", "4", "5", "-99"]),
        "use/use_ever_own": random.choice(["yes", "no"]),
        "use/use_frequency": random.choice(["0", "2", "3", "5", "7"]),  # PLANTED DEFECT
        "per/per_useful_ext": str(random.randint(0, 5)),
        "cls/cls_enum_comment": random.choice(["OK.", ""]),
    })
    species = random.sample(SPECIES, n_lvstk) if n_lvstk else []
    rec["_repeats"] = {"frm/frm_livestock": [{
        "lvstk_species": sp,
        "lvstk_n": maybe_code(random.randint(1, 40), p=0.1),
    } for sp in species]}
    return rec


# ------------------------------------------------------------------ Form C --
def gen_c() -> dict:
    reg = random.choice(["yes", "no"])
    issue = random.choice(["yes", "no"])
    working = random.choice(["yes", "no"])
    rec = {
        "adm/adm_enum_id": f"enum_{random.randint(1, 3):02d}",
        "adm/adm_mode": "monitoring",
        "adm/adm_adm1": "north",
        "adm/adm_adm2": random.choice(DISTRICTS["north"]),
        "rsp/rsp_roster_id": f"sc_{random.randint(1, 6):03d}",
        "rsp/rsp_sex": random.choice(["female", "male"]),
        "rsp/rsp_role": "scaling_champion",
        "tec/tec_app_functional": working,
        "mon/mon_reg_2w": reg,
        "mon/mon_rated_ability": maybe_code(random.randint(1, 5), p=0.1),
        "mon/mon_issue_open": issue,
        "cls/cls_enum_comment": random.choice(["Routine visit.", ""]),
    }
    if working == "no":
        rec["mon/mon_tool_status"] = random.choice(["App crashes on start.", "Cannot log in.", "Phone storage full."])
    if reg == "yes":
        total = random.randint(1, 40)
        m = random.randint(0, total)
        rec.update({"mon/mon_reg_total": str(total),
                    "mon/mon_reg_m": str(m),
                    "mon/mon_reg_f": str(total - m)})
    if issue == "yes":
        rec["mon/mon_action_taken"] = pick_multi(ACTIONS, 3)
    return rec


# ------------------------------------------------- Form T (single test) ----
def gen_t() -> dict:
    """ssv_template_test — the level-1 form: every module, net_alters repeat."""
    if random.random() < 0.1:
        rec = adm_block(consented=False)
        rec["adm/adm_adm3"] = "Sector A"
        rec["cls/cls_enum_comment"] = "Declined after introduction."
        return rec
    rec = adm_block()
    rec["adm/adm_adm3"] = random.choice(["Sector A", "Sector B", ""])
    rec.update(rsp_block(roster=True, educ=True))
    freq = random.choice(["0", "1", "2", "4", "5", "7"])
    wtp = random.choice(["yes", "no"])
    registered = random.choice(["yes", "no"])
    n_alters = random.randint(0, 3)
    rec.update({
        "tec/tec_phone_own": random.choice(["yes", "no"]),
        "tec/tec_net_voice": str(random.randint(1, 5)),
        "kno/kno_problem_seen_12m": random.choice(["yes", "no"]),
        "kno/kno_symptoms": pick_multi(["yellowing", "wilting", "premature_ripening"]),
        "kno/kno_tool_aware": pick_multi(["app", "chatbot", "helpline"]),
        "exp/exp_registered": registered,
        "use/use_ever_own": random.choice(["yes", "no"]),
        "use/use_freq": freq,
        "per/per_useful_ext": str(random.randint(0, 5)),
        "per/per_conf_advice": str(random.randint(1, 5)),
        "per/per_wtp": wtp,
        "out/out_impact_production": str(random.randint(0, 5)),
        "out/out_practice_prevent": pick_multi(PRACTICES),
        "out/out_contrib_pct": str(random.randint(0, 4)),
        "eco/eco_rev_product_12m": maybe_code(random.randrange(0, 500001, 500)),
        "eco/eco_share_ag_12m": random.choice(["0", "1", "2", "3", "4", "5", "-99"]),
        "net/net_gen_n": str(n_alters),
        "cls/cls_enum_comment": random.choice(["OK.", "Some interruptions.", ""]),
    })
    if rec["tec/tec_phone_own"] == "yes":
        rec["tec/tec_phone_type"] = random.choice(["basic", "feature", "smartphone"])
    if registered == "yes":
        rec["exp/exp_visit_times"] = maybe_code(random.randint(0, 12))
    if freq in ("0", "1", "2"):
        rec["use/use_nonuse_reason"] = pick_multi(NONUSE)
    if wtp == "yes":
        rec["per/per_wtp_amount"] = maybe_code(random.randrange(100, 2001, 100))
    ALTER_ROLES_T = ["co_village_farmer", "other_village_farmer", "trader", "extension"]
    rec["_repeats"] = {"net/net_alters": [{
        "alter_name": f"{random.choice(FIRST)} {random.choice(LAST)}",
        "alter_sex": random.choice(["female", "male"]),
        "alter_role": random.choice(ALTER_ROLES_T),
        "alter_freq": str(random.randint(0, 5)),
        "alter_trust": maybe_code(random.randint(1, 5)),
    } for _ in range(n_alters)]}
    return rec


FORMS = {
    "t": ("ssv_template_test", "2026100501", gen_t),
    "a": ("ssv_tpl_a_adoption", "2026100501", gen_a),
    "b": ("ssv_tpl_b_baseline", "2026100501", gen_b),
    "c": ("ssv_tpl_c_monitoring", "2026100501", gen_c),
}
ASSET_ENV = {"t": "KOBO_ASSET_T", "a": "KOBO_ASSET_A",
             "b": "KOBO_ASSET_B", "c": "KOBO_ASSET_C"}


def to_xml(form_id: str, version: str, rec: dict) -> str:
    """Build the XForm instance: nested groups, repeats spliced into parents."""
    tree = {}
    for path, value in rec.items():
        if path == "_repeats":
            continue
        parts = path.split("/")
        node = tree
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value

    def emit(node) -> str:
        out = []
        for key, val in node.items():
            if isinstance(val, dict):
                out.append(f"<{key}>{emit(val)}</{key}>")
            elif val != "":
                out.append(f"<{key}>{escape(str(val))}</{key}>")
            else:
                out.append(f"<{key}/>")
        return "".join(out)

    doc = (f'<{form_id} id="{form_id}" version="{version}">' + emit(tree)
           + f"<meta><instanceID>uuid:{uuid.uuid4()}</instanceID></meta>"
           + f"</{form_id}>")

    for rg_path, instances in (rec.get("_repeats") or {}).items():
        parent, rg = rg_path.rsplit("/", 1)
        reps = "".join(
            f"<{rg}>" + "".join(
                f"<{k}>{escape(str(v))}</{k}>" for k, v in inst.items() if v != "")
            + f"</{rg}>"
            for inst in instances)
        if not reps:
            continue
        closer = f"</{parent}>"
        if closer in doc:
            doc = doc.replace(closer, reps + closer, 1)
        else:
            doc = doc.replace("<meta>", f"<{parent}>{reps}</{parent}><meta>", 1)
    return doc


def submit(session: requests.Session, xml: str) -> int:
    # The OpenRosa /submission path is the supported route; the legacy
    # /api/v1/submissions endpoint is deprecated (returns 410 Gone on
    # kobotoolbox.org) but kept as a fallback for older self-hosted servers.
    # If every path fails, report the FIRST path's status — a 404 from
    # /submission means "form identifier not found" and must not be masked
    # by the legacy path's 410.
    first = 0
    for path in ("/submission", "/api/v1/submissions"):
        resp = session.post(
            f"{KC_URL}{path}",
            files={"xml_submission_file": ("submission.xml", xml, "text/xml")},
            headers={"X-OpenRosa-Version": "1.0"},
            timeout=60,
        )
        first = first or resp.status_code
        if resp.status_code not in (404, 410):
            return resp.status_code
    return first


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-n", type=int, default=10, help="submissions per form (default 10)")
    ap.add_argument("--form", choices=[*FORMS, "all"], default="all",
                    help="'all' = the three-form exercise (a+b+c); 't' is always explicit")
    ap.add_argument("--dry-run", action="store_true",
                    help="print one generated XML per selected form and exit")
    args = ap.parse_args()

    selected = ["a", "b", "c"] if args.form == "all" else [args.form]

    def identifier(key: str, form_id: str) -> str:
        """Hosted KPI matches submissions on the asset UID; form_id is the
        fallback for legacy self-hosted servers."""
        uid = os.environ.get(ASSET_ENV[key], "").strip()
        if not uid and "kobotoolbox.org" in KC_URL:
            print(f"warning: {ASSET_ENV[key]} not set — hosted KoboToolbox "
                  f"expects the asset UID as the form identifier; falling "
                  f"back to '{form_id}' (likely HTTP 404)", file=sys.stderr)
        return uid or form_id

    if args.dry_run:
        for key in selected:
            form_id, version, gen = FORMS[key]
            version = FORM_VERSION_OVERRIDE or version
            ident = identifier(key, form_id)
            print(f"<!-- {form_id} as {ident} -->\n{to_xml(ident, version, gen())}\n")
        return
    if not TOKEN:
        sys.exit("KOBO_TOKEN is not set")

    session = requests.Session()
    session.headers["Authorization"] = f"Token {TOKEN}"

    for key in selected:
        form_id, version, gen = FORMS[key]
        version = FORM_VERSION_OVERRIDE or version
        form_id = identifier(key, form_id)
        ok = 0
        for i in range(args.n):
            status = submit(session, to_xml(form_id, version, gen()))
            if status in (201, 202):
                ok += 1
            else:
                print(f"{form_id} #{i + 1}: HTTP {status}", file=sys.stderr)
        print(f"{form_id}: {ok}/{args.n} submissions accepted at {KC_URL}")


if __name__ == "__main__":
    main()

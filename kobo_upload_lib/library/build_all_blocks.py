#!/usr/bin/env python3
"""Build one KoboToolbox Question Library block per module of the Standardized
Survey Vocabulary (currently v1.2), in the order the modules appear in the vocabulary
document, into ../library-blocks/NN_ssv_<group>_block.xlsx.

Sources of truth, in priority order, for each variable:
  1. a hand-built module (ADM: build_library_adm.py) or an explicit OVERRIDE;
  2. crosswalk.csv — the type/scale the warehouse already expects (and the
     repeat-group children for NET and FRM);
  3. the vocabulary's response-set descriptor ("S4", "Multi + other",
     "Integer", ...), mapped by the rules in map_descriptor().

Variables whose response set is a study-specific structure (grids, batteries,
mixed blocks, repeat designs not in the crosswalk) are emitted as a
[DESIGN REQUIRED] note carrying the definition, so the block documents the
concept without inventing a shape. The run prints a report and writes
library-blocks/README.md listing, per module, what is a ready question and
what still needs design.

Usage:  python3 build_all_blocks.py          (from the library/ folder)
        for f in ../library-blocks/*.xlsx; do xls2xform "$f" /tmp/x.xml; done
"""
import csv
import json
import os
import re
import sys
from collections import defaultdict, OrderedDict

from ssvlib import r, c, S, scale_list, write_block, CODES

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "vocabulary", "pilot", "library-blocks-v1.2")
VOCAB = json.load(open(os.path.join(HERE, "..", "vocabulary", "pilot", "vocabulary_v1.2.json"), encoding="utf-8"))
VERSION = VOCAB["vocabulary"]

# ---------------------------------------------------------------- scales ----
INTEGER_SCALES = {"S10": (0, 5), "S12": (1, 9), "S30": (0, 7)}   # integer ranges, not lists
SCALE_POINTS = {}
for sc in VOCAB["scales"]:
    pts = []
    for part in sc["coding"].split(";"):
        m = re.match(r"\s*([−-]?\d+)\s*=\s*(.+)", part)
        if m:
            code = m.group(1).replace("−", "-")
            pts.append((code, m.group(2).strip()))
    if pts:
        SCALE_POINTS[sc["id"]] = pts


def scale_choices(sid):
    lst = sid.lower()
    if lst in S:
        return S[lst]
    return [c(lst, code, label) for code, label in SCALE_POINTS[sid]]


# ------------------------------------------------------------- crosswalk ----
XW = defaultdict(list)          # module -> rows
XW_BY_VAR = {}
with open(os.path.join(HERE, "..", "vocabulary", "pilot", "crosswalk_v1.2.csv"), newline="", encoding="utf-8") as fh:
    for row in csv.DictReader(fh):
        if not row.get("variable", "").strip():
            continue
        XW[row["module"].strip()].append(row)
        XW_BY_VAR.setdefault((row["module"].strip(), row["variable"].strip()), row)

# ------------------------------------------------------------- overrides ----
# name -> list of survey rows (choices via CHOICE_OVERRIDES). Used where the
# descriptor is a compound the mapper cannot shape well but the answer is known.
PHONE_C = "regex(., '^\\+?[0-9]{9,13}$')"
OVERRIDES = {
    "rsp_sex": [r("select_one sex", "rsp_sex", "Sex of respondent", required="yes")],
    "rsp_age": [r("integer", "rsp_age", "Age in completed years", hint="-98 refused, -99 don't know",
                  constraint=f"{CODES} or (. >= 16 and . <= 120)", cmsg="16-120, or -97 / -98 / -99")],
    "rsp_educ_years": [r("integer", "rsp_educ_years", "Education: completed years of schooling",
                         hint="-98 refused, -99 don't know", constraint=f"{CODES} or (. >= 0 and . <= 25)",
                         cmsg="0-25, or -97 / -98 / -99")],
    "rsp_phone1": [r("text", "rsp_phone1", "Primary phone number", hint="Digits only, with country code where used.",
                     constraint=PHONE_C, cmsg="9-13 digits, optional leading +")],
    "rsp_phone2": [r("text", "rsp_phone2", "Alternate or trusted phone number (for incentive delivery)",
                     constraint=PHONE_C, cmsg="9-13 digits, optional leading +")],
    "rsp_recontact": [
        r("select_one yes_no", "rsp_recontact", "May we call you back for a follow-up interview?", required="yes"),
        r("select_one yes_no", "rsp_recontact_sms", "May we send you SMS messages about this study?",
          relevant="${rsp_recontact}='yes'"),
        r("text", "rsp_recontact_number", "Preferred number for recontact", relevant="${rsp_recontact}='yes'",
          constraint=PHONE_C, cmsg="9-13 digits, optional leading +"),
    ],
    "rsp_group_member": [
        r("select_one yes_no", "rsp_group_member", "Is the respondent a member of a producer organisation, cooperative or farmer group?"),
        r("select_one rsp_group_type", "rsp_group_type", "Type of group", relevant="${rsp_group_member}='yes'"),
        r("text", "rsp_group_name", "Name of the group", relevant="${rsp_group_member}='yes'"),
    ],
    "hhd_size": [r("integer", "hhd_size", "How many people live in this household (sharing meals)?",
                   constraint=f"{CODES} or (. >= 1 and . <= 30)", cmsg="1-30, or -97 / -98 / -99")],
    "mon_activity": [
        r("select_one yes_no", "mon_reg_2w", "In the last two weeks, did you register any farmers for the service?", required="yes"),
        r("integer", "mon_reg_total", "How many farmers did you register in the last two weeks?",
          relevant="${mon_reg_2w}='yes'", required="yes", constraint=". >= 0 and . <= 500", cmsg="0-500"),
        r("integer", "mon_reg_m", "... of whom male", relevant="${mon_reg_2w}='yes'", required="yes",
          constraint=". >= 0 and . <= ${mon_reg_total}", cmsg="cannot exceed the total"),
        r("integer", "mon_reg_f", "... of whom female", relevant="${mon_reg_2w}='yes'", required="yes",
          constraint=". + ${mon_reg_m} = ${mon_reg_total}", cmsg="male + female must equal the total"),
        r("note", "mon_activity_note",
          "[PATTERN] Repeat the gate + total + _m + _f block for each activity in the study's recall window "
          "(_2w), e.g. mon_visit_*, mon_demo_*. Keep total = m + f as a constraint."),
    ],
    "mon_tool_status": [
        r("text", "mon_tool_status", "Describe any problem with the tool on the agent's device",
          hint="Whether the tool works is recorded once, in tec_app_functional (TEC block, verified on the device).",
          appearance="multiline"),
    ],
    "mon_issue_log": [
        r("select_one yes_no", "mon_issue_open", "Did the agent report a challenge with the tool or the work?", required="yes"),
        r("select_one yes_no", "mon_issue_resolved", "Was it resolved on the spot?", relevant="${mon_issue_open}='yes'"),
        r("select_multiple mon_action_taken", "mon_action_taken", "Corrective actions taken", relevant="${mon_issue_open}='yes'"),
        r("text", "mon_action_taken_oth", "Other action (specify)",
          relevant="selected(${mon_action_taken}, 'other')"),
    ],
    "nds_topic_ranked": [
        r("begin_repeat", "nds_topic_ranked", "Topics or needs, most important first",
          hint="Add one entry per topic, in order of importance; stop when the respondent has no more."),
        r("text", "nds_topic", "Topic or need"),
        r("calculate", "nds_topic_rank", calc="position(..)"),
        r("end_repeat"),
    ],
    "env_land_status": [
        r("select_one s35", "env_land_status", "How degraded is the land?"),
        r("select_one s19", "env_land_change", "Over the last 5 years, how has the condition of the land changed?"),
        r("select_multiple env_land_change_type", "env_land_change_type", "What kinds of change? (select all that apply)",
          relevant="${env_land_change}!='' and ${env_land_change}!='3'"),
        r("text", "env_land_change_type_oth", "Other change (specify)",
          relevant="selected(${env_land_change_type}, 'other')"),
    ],
    "cls_sup_qa": [
        r("date", "cls_sup_date", "Supervisor: date of inspection"),
        r("select_one yes_no", "cls_sup_checked", "Supervisor: questionnaire checked and certified complete"),
        r("text", "cls_sup_comment", "Supervisor: comments", appearance="multiline"),
    ],
    "cls_recruit": [
        r("select_one yes_no", "cls_recruit_partner", "Would you be willing to partner with the project in future activities?"),
        r("select_one yes_no", "cls_recruit_train", "Would you be willing to be trained for a role in the project (e.g. promoter)?"),
    ],
    "cls_incentive": [
        r("note", "cls_incentive_script", "Read: Thank you for your time. As a token of appreciation you will receive [INCENTIVE] by [CHANNEL]."),
        r("select_one yes_no", "cls_incentive_confirm", "Respondent confirms the incentive details are understood", required="yes"),
    ],
}
CHOICE_OVERRIDES = {
    "rsp_group_type": [c("rsp_group_type", "cooperative", "Cooperative"), c("rsp_group_type", "producer_org", "Producer organisation"),
                       c("rsp_group_type", "farmer_group", "Farmer / self-help group"), c("rsp_group_type", "other", "Other")],
    "mon_action_taken": [c("mon_action_taken", "retrained", "Re-trained on the tool"), c("mon_action_taken", "replaced_device", "Device repaired or replaced"),
                         c("mon_action_taken", "escalated", "Escalated to supervisor"), c("mon_action_taken", "other", "Other (specify)")],
    "env_land_change_type": [c("env_land_change_type", f"opt_{i}", f"Option {i} (replace with the study's list)") for i in (1, 2, 3)]
                            + [c("env_land_change_type", "other", "Other (specify)")],
}
# vocabulary rows fully covered by a crosswalk repeat group (module, var name pattern) -> repeat path
REPEAT_COVERS = {("net", "net_alter roster"): "net/net_alters", ("frm", "frm_livestock"): "frm/frm_livestock"}
# vocabulary rows to skip entirely (platform metadata handled by the host form)
SKIP = {"adm_date / adm_start / adm_end"}


# ------------------------------------------------------------- utilities ----
def ident(name):
    n = re.sub(r"[^a-z0-9_]", "_", name.strip().lower())
    return re.sub(r"_+", "_", n).strip("_")


def expand_names(raw):
    """'a / b', 'a / _3y', 'a … a4', 'x_s/w/o/t' -> list of concrete names; '*' -> []"""
    raw = raw.strip()
    if "*" in raw:
        return []
    if "…" in raw:
        a, b = [x.strip() for x in raw.split("…")]
        ma, mb = re.match(r"(.*?)(\d+)$", a), re.match(r"(.*?)(\d+)$", b)
        if ma and mb and ma.group(1) == mb.group(1):
            return [f"{ma.group(1)}{i}" for i in range(int(ma.group(2)), int(mb.group(2)) + 1)]
    if " / " in raw:
        parts = [x.strip() for x in raw.split(" / ")]
        out = [parts[0]]
        for p in parts[1:]:
            if p.startswith("_"):
                base = re.sub(r"_\w+$", "", parts[0])   # swap the trailing suffix (recall window)
                out.append(base + p)
            else:
                out.append(p)
        return out
    m = re.match(r"^(\w+_)([a-z])((?:/[a-z])+)$", raw)        # eli_swot_s/w/o/t
    if m:
        return [m.group(1) + x for x in [m.group(2)] + m.group(3).strip("/").split("/")]
    return [raw.replace(" ", "_")]


def placeholder_list(name, extra=()):
    rows = [c(name, f"opt_{i}", f"Option {i} (replace with the study's list)") for i in (1, 2, 3)]
    rows += [c(name, e, {"other": "Other (specify)", "none": "None of these", "dk": "Don't know"}[e]) for e in extra]
    return rows


def numbered_list(name, n):
    return [c(name, str(i), f"Point {i} (replace with the scale label)") for i in range(n, 0, -1)]


# ---------------------------------------------------------- the mapper ----
def map_descriptor(name, label, hint, desc):
    """Return (survey_rows, choice_rows, status) for one concrete variable."""
    d = desc.lower()
    rows, choices = [], []
    status = "question"

    def oth(rel_expr):
        rows.append(r("text", f"{name}_oth", "Other (specify)", relevant=rel_expr))

    # ---- structures the mapper must not guess ------------------------------
    if any(k in d for k in ("grid", "battery", "×", "per item", "per type", "per season", "mixed",
                            "structured", "pattern", "script", "block", "family", "gate", "bnf_",
                            "repeat", "as rsp_educ", "recall +", "subset")):
        rows.append(r("note", f"{name}_design", f"[DESIGN REQUIRED] {name}: {label}",
                      hint=f"Response set: {desc}. Build this structure per study, keeping the '{name}' prefix; "
                           f"add each resulting variable to crosswalk.csv."))
        return rows, choices, "placeholder"

    m = re.match(r"^s(\d+)", d)
    # ---- scale-led -------------------------------------------------------
    if m:
        sid = "S" + m.group(1)
        if sid == "S32":
            rows.append(r("note", f"{name}_design", f"[DESIGN REQUIRED] {name}: {label}", hint=f"Response set: {desc}."))
            return rows, choices, "placeholder"
        if sid in INTEGER_SCALES:
            lo, hi = INTEGER_SCALES[sid]
            rows.append(r("integer", name, label, hint=hint, constraint=f"{CODES} or (. >= {lo} and . <= {hi})",
                          cmsg=f"{lo}-{hi}, or -97 / -98 / -99"))
        elif sid == "S1":
            rows.append(r("select_one yes_no", name, label, hint=hint))
        else:
            rows.append(r(f"select_one {sid.lower()}", name, label, hint=hint))
            choices += scale_choices(sid)
        yes = f"${{{name}}}='yes'"
        rest = d[len(m.group(0)):]
        # companions after a yes/no or scale
        if "+ why" in rest or "+ multi" in rest:
            rows.append(r(f"select_multiple {name}_why", f"{name}_why", "Why? (select all that apply)",
                          relevant=yes if sid == "S1" else ""))
            choices += placeholder_list(f"{name}_why", ("other",))
            oth(f"selected(${{{name}_why}}, 'other')")
        if "+ integer" in rest:
            rows.append(r("integer", f"{name}_n", "How many?", relevant=yes if sid == "S1" else "",
                          constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
        if "+ currency" in rest:
            rows.append(r("decimal", f"{name}_amount", "Amount (local currency)", relevant=yes if sid == "S1" else "",
                          constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
        if "+ text" in rest:
            rows.append(r("text", f"{name}_txt", "Details", relevant=yes if sid == "S1" else ""))
        if "+ coded" in rest:
            rows.append(r(f"select_one {name}_type", f"{name}_type", "Type", relevant=yes if sid == "S1" else ""))
            choices += placeholder_list(f"{name}_type", ("other",))
        if "+ s11" in rest:
            rows.append(r("select_one s11", f"{name}_quality", "Rate the quality", relevant=yes))
            choices += scale_choices("S11")
        if "×2" in rest and sid == "S1":
            rows.append(r("select_one yes_no", f"{name}_2", f"{label} — second item (rename per study)"))
        return rows, choices, status

    # ---- typed families ----------------------------------------------------
    if "geopoint" in d:
        rows.append(r("geopoint", name, label, hint=hint))
    elif "barcode" in d:
        rows.append(r("barcode", name, label, hint=hint))
    elif d == "flag":
        rows.append(r("calculate", name, calc="'no'"))
    elif "datetime" in d or d.startswith("date"):
        rows.append(r("date", name, label, hint=hint))
    elif "value + unit" in d:
        rows.append(r("decimal", name, label, hint=hint, constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
        rows.append(r(f"select_one {name}_unit", f"{name}_unit", "Unit"))
        choices += placeholder_list(f"{name}_unit", ("other",))
    elif d.startswith("numeric"):
        mm = re.search(r"(\d+)\s*[–-]\s*(\d+)", d)
        lo, hi = (mm.group(1), mm.group(2)) if mm else ("0", "999")
        rows.append(r("integer", name, label, hint=hint, constraint=f"{CODES} or (. >= {lo} and . <= {hi})",
                      cmsg=f"{lo}-{hi}, or -97 / -98 / -99"))
    elif d.startswith("integer"):
        rows.append(r("integer", name, label, hint=hint, constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
        if "roster" in d:
            rows.append(r("text", f"{name}_names", "Names or IDs of the people (optional referral roster)", appearance="multiline"))
        if "numeric" in d:
            rows.append(r("decimal", f"{name}_value", "Value", constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
    elif "roster" in d:
        rows.append(r(f"select_one {name}", name, label, hint=(hint + " Replace the placeholder list with the roster (or use a select_one_from_file).").strip()))
        choices += placeholder_list(name, ("other",) if "other" in d else ())
        if "other" in d:
            oth(f"${{{name}}}='other'")
    elif "multi" in d:
        mm = re.search(r"max (\d+)", d)
        rows.append(r(f"select_multiple {name}", name, label, hint=hint,
                      constraint=f"count-selected(.) <= {mm.group(1)}" if mm else "",
                      cmsg=f"Select at most {mm.group(1)}" if mm else ""))
        extra = tuple(e for e in ("other", "none") if e in d)
        choices += placeholder_list(name, extra)
        if "other" in d:
            oth(f"selected(${{{name}}}, 'other')")
        if "open" in d:
            rows.append(r("text", f"{name}_open", "Anything else? (open)", appearance="multiline"))
        if "s27" in d:
            rows.append(r("select_one s27", f"{name}_effect", "How effective was it?"))
            choices += scale_choices("S27")
        if "s19" in d:
            rows.append(r("select_one s19", f"{name}_change", "How did the quantity change?"))
            choices += scale_choices("S19")
        if "currency" in d:
            rows.append(r("decimal", f"{name}_amount", "Amount paid (local currency)", constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
        if "integers" in d:
            rows.append(r("integer", f"{name}_n", "Number", constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
    elif "currency" in d:
        rows.append(r("decimal", name, label, hint=(hint + " Local currency; 0 = none.").strip(),
                      constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
    elif any(k in d for k in ("coded", "list", "set", "codelist")):
        rows.append(r(f"select_one {name}", name, label, hint=hint))
        extra = ("other",) if "other" in d else ()
        choices += placeholder_list(name, extra)
        if "other" in d:
            oth(f"${{{name}}}='other'")
        if "integer" in d:
            rows.append(r("integer", f"{name}_n", "How many?", constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
        if "s20" in d:
            rows.append(r("select_one s20", f"{name}_recency", "When most recently?"))
            choices += scale_choices("S20")
        if "5-pt" in d:
            rows.append(r(f"select_one {name}_rating", f"{name}_rating", "Rating"))
            choices += numbered_list(f"{name}_rating", 5)
        if "s11" in d:
            rows.append(r("select_one s11", f"{name}_rating", "Rating"))
            choices += scale_choices("S11")
    elif d.startswith("text"):
        rows.append(r("text", name, label, hint=hint, appearance="multiline" if "open" in d or "comment" in name else ""))
    elif re.match(r"^\d-pt", d):
        n = int(d[0])
        rows.append(r(f"select_one {name}", name, label, hint=hint + f" ({d})"))
        choices += numbered_list(name, n)
    elif "numeric pair" in d:
        rows.append(r("decimal", f"{name}_1", label + " — first value", constraint=f"{CODES} or . >= 0", cmsg="0 or more"))
        rows.append(r("decimal", f"{name}_2", label + " — second value", constraint=f"{CODES} or . >= 0", cmsg="0 or more"))
        rows.append(r("text", f"{name}_txt", "Details"))
    else:
        rows.append(r("note", f"{name}_design", f"[DESIGN REQUIRED] {name}: {label}", hint=f"Response set: {desc}."))
        status = "placeholder"
    return rows, choices, status


def from_crosswalk(mod, name, label, hint, desc):
    """Type the variable the way the warehouse already expects it."""
    row = XW_BY_VAR.get((mod, name))
    if not row or row.get("repeat_group", "").strip():
        return None
    if row["kobo_path"].strip().split("/")[-1] != name:   # stored under another name (e.g. a calculated score)
        return None
    t, scale = row["pg_type"].strip(), row["scale"].strip()
    d = desc.lower()
    if t == "yesno":
        return map_descriptor(name, label, hint, "S1" + d[2:] if d.startswith("s1") else "S1")
    if t == "numeric" and scale:
        return map_descriptor(name, label, hint, scale + (d[len(scale):] if d.lower().startswith(scale.lower()) else ""))
    if t == "numeric":
        dec = any(k in name for k in ("land", "rev", "amount", "income", "area", "share", "price", "expenditure"))
        rows = [r("decimal" if dec else "integer", name, label, hint=hint, constraint=f"{CODES} or . >= 0",
                  cmsg="0 or more, or -97 / -98 / -99")]
        return rows, [], "question"
    if t == "select_multiple":
        return map_descriptor(name, label, hint, "Multi" + (" + other" if "other" in d else "") + (" + none" if "none" in d else "")
                              + (" + currency" if "currency" in d else ""))
    return None   # text: let the descriptor decide (coded vs free text)


def repeat_rows(mod, rg_path):
    """A begin_repeat block from the crosswalk's repeat rows (types from pg_type)."""
    rg = rg_path.split("/")[-1]
    gate = f"{rg}_n" if any(x["variable"] == f"{rg}_n" for x in XW[mod]) else ""
    rows = [r("begin_repeat", rg, rg.replace("_", " ").capitalize(), rcount=f"${{{gate}}}" if gate else "")]
    choices = []
    for x in XW[mod]:
        if x["repeat_group"].strip() != rg_path:
            continue
        v, t, sc = x["variable"], x["pg_type"].strip(), x["scale"].strip()
        lbl = x.get("description", v).split("(")[0].strip()
        if t == "numeric" and sc:
            rows.append(r(f"select_one {sc.lower()}", v, lbl))
            choices += scale_choices(sc)
        elif t == "numeric":
            rows.append(r("integer", v, lbl, constraint=f"{CODES} or . >= 0", cmsg="0 or more, or -97 / -98 / -99"))
        elif t == "yesno":
            rows.append(r("select_one yes_no", v, lbl))
        elif v.endswith("_sex"):
            rows.append(r("select_one sex", v, lbl))
            choices += S["sex"]
        elif v.endswith(("_role", "_species")):
            rows.append(r(f"select_one {v}", v, lbl))
            choices += placeholder_list(v, ("other",))
        else:
            rows.append(r("text", v, lbl))
    rows.append(r("end_repeat"))
    return rows, choices


def dedupe_choices(choices):
    seen, out = set(), []
    for ch in choices:
        key = (ch[0], ch[1])
        if key not in seen:
            seen.add(key)
            out.append(ch)
    return out


# ---------------------------------------------------------- build all ----
def build_module(m):
    code, grp = m["code"], m["prefix"].rstrip("_")
    if code == "ADM":
        import build_library_adm as adm
        return adm.SURVEY, adm.CHOICES, {"questions": sum(1 for x in adm.SURVEY if x[0] not in ("begin_group", "end_group", "note")), "placeholders": []}
    survey = [r("begin_group", grp, m["title"], hint=f"Standardized Survey Vocabulary v{VERSION} — Module {code}. Keep question names unchanged.")]
    choices = []
    report = {"questions": 0, "placeholders": []}
    covered_repeats = set()
    for raw_name, definition, desc, sources in m["vars"]:
        if raw_name in SKIP:
            continue
        label = definition.split(". ")[0].rstrip(".")
        hint = (definition[len(label) + 1:].strip(". ") + (f" Sources: {sources}." if sources else "")).strip()
        key = (grp, raw_name)
        if key in REPEAT_COVERS:
            rows, ch = repeat_rows(grp, REPEAT_COVERS[key])
            gate = REPEAT_COVERS[key].split("/")[-1] + "_n"
            if gate in {x["variable"] for x in XW[grp]} and not any(x[1] == gate for x in survey):
                survey.append(r("integer", gate, f"How many? ({gate})", constraint=f"{CODES} or (. >= 0 and . <= 10)", cmsg="0-10"))
            survey += rows
            choices += ch
            report["questions"] += len(rows) - 2
            continue
        names = expand_names(raw_name)
        if not names:                                    # e.g. per_benefit_*
            nm = ident(raw_name.replace("*", "item"))
            survey.append(r("note", f"{nm}_design", f"[DESIGN REQUIRED] {raw_name}: {label}",
                            hint=f"Response set: {desc}. One question per item in the study's battery, named {raw_name.replace('*', '<item>')}."))
            report["placeholders"].append(raw_name)
            continue
        for nm in names:
            nm = ident(nm)
            if nm in OVERRIDES:
                rows, ch, status = OVERRIDES[nm], CHOICE_OVERRIDES.get(nm, []), "question"
                for row in rows:
                    ln = row[0].split()
                    if len(ln) == 2 and ln[1] in CHOICE_OVERRIDES:
                        ch = ch + CHOICE_OVERRIDES[ln[1]]
                if any(row[0] == "select_one sex" for row in rows):
                    ch = ch + S["sex"]
                for row in rows:
                    ln = row[0].split()
                    if len(ln) == 2 and re.fullmatch(r"s\d+", ln[1]):
                        ch = ch + scale_choices(ln[1].upper())
            else:
                mapped = from_crosswalk(grp, nm, label, hint, desc)
                rows, ch, status = mapped if mapped else map_descriptor(nm, label, hint, desc)
            survey += rows
            choices += ch
            if status == "placeholder":
                report["placeholders"].append(nm)
            else:
                report["questions"] += sum(1 for x in rows if x[0] not in ("note", "begin_repeat", "end_repeat"))
    survey.append(r("end_group"))
    # yes/no list whenever used
    if any("yes_no" in x[0] for x in survey):
        choices = S["yes_no"] + choices
    return survey, dedupe_choices(choices), report


def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = []
    for m in VOCAB["modules"]:
        survey, choices, rep = build_module(m)
        grp = m["prefix"].rstrip("_")
        fname = f"{m['order']:02d}_ssv_{grp}_block.xlsx"
        write_block(os.path.join(OUT, fname), survey, choices)
        manifest.append((m["order"], m["code"], m["title"], fname, rep))
    lines = [f"# Question Library blocks — Standardized Survey Vocabulary v{VERSION}", "",
             "One KoboToolbox Question Library block per module, numbered in the order the modules appear in the",
             "vocabulary document. Generated by `library/build_all_blocks.py`; do not edit the .xlsx files by hand —",
             "edit the builder (or `crosswalk.csv`, or the overrides) and regenerate. Every block validates with pyxform.", "",
             "Upload: Library → Create Library Item → Upload an XLSForm. Insert: form builder → Add from Library.",
             "See `library/README.md` for customization and the consent gate.", "",
             "| # | Module | File | Ready questions | Needs study-specific design |", "|---|---|---|---|---|"]
    for order, code, title, fname, rep in manifest:
        ph = ", ".join(f"`{p}`" for p in rep["placeholders"]) or "—"
        lines.append(f"| {order} | {code} — {title} | `{fname}` | {rep['questions']} | {ph} |")
    lines += ["", "**Ready questions** carry canonical names and typed response sets (scale lists from the scale library,",
              "reserved codes admitted on numerics, other/specify companions). **Needs study-specific design** marks",
              "variables whose response set is a grid, battery, mixed block or study-defined structure: the block",
              "carries a `[DESIGN REQUIRED]` note with the definition so the concept is not lost, and the study builds",
              "the questions under the same name prefix, then adds them to `crosswalk.csv`.", "",
              "Placeholder choice lists (`opt_1 … opt_3`, enumerator roster, gazetteer) must be replaced with the",
              "study's lists before deployment; the list *names* stay as they are."]
    open(os.path.join(OUT, "README.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\nmanifest written; totals:",
          sum(r["questions"] for *_, r in manifest), "questions,",
          sum(len(r["placeholders"]) for *_, r in manifest), "design placeholders")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Write crosswalk_v1.3.csv: crosswalk.csv + the v1.3 block variables.

  * ADM/RSP/PRO/FSN additions at their v1.3 block paths;
  * every TRL question at its trl/... path (from 24_ssv_trl_block.xlsx);
  * alias rows for the BioSSA cassava form (CAS) deployed from v1.2, whose
    trial items sit under plt/...: same canonical trl_ variable, second
    kobo_path, so generate_views.py COALESCEs both into one column;
  * the PVM study variables (_rec etc.) from the CAS/PVM crosswalk additions,
    unchanged (study-level variables under the v1.3 _rec convention).

Repeat groups: generate_views.py builds one view per repeat path, so the CAS
repeats keep their own views (v_plt_plt_plants, ...) under module 'trl' with
the trl_ child names, beside the native v_trl_trl_plants etc. A UNION view
over both is in the CHANGELOG if you want one table per repeat.

Usage (from library/):  python3 build_crosswalk_v1_3.py   (writes vocabulary/pilot/crosswalk_v1.3.csv)
"""
import csv
import os
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "vocabulary", "pilot")
ADD = os.path.join(HERE, "examples", "revised_questionnaires_cas_pvam", "crosswalk_additions.csv")
TRL = os.path.join(ROOT, "library-blocks-v1.3", "24_ssv_trl_block.xlsx")
COLS = ["module", "variable", "kobo_path", "repeat_group", "pg_type", "scale", "keep_code", "description"]


def row(mod, var, path, rg, t, scale="", keep="n", desc=""):
    return dict(zip(COLS, [mod, var, path, rg, t, scale, keep, desc]))


def pg_type(xtype, name):
    b = xtype.split()[0]
    if b in ("integer", "decimal"):
        return "numeric", "y"
    if b == "select_multiple":
        return "select_multiple", "n"
    if b == "date":
        return "date", "n"
    if xtype == "select_one yes_no":
        return "yesno", "n"
    return "text", "n"


def trl_rows():
    ws = load_workbook(TRL)["survey"]
    path, reps, out = [], [], []
    for r in ws.iter_rows(min_row=2, values_only=True):
        t, name, label = (r[0] or ""), (r[1] or ""), (r[2] or "")
        b = t.split()[0] if t else ""
        if b in ("begin_group", "begin_repeat"):
            path.append(name)
            if b == "begin_repeat":
                reps.append("/".join(path))
            continue
        if b in ("end_group", "end_repeat"):
            if b == "end_repeat":
                reps.pop()
            path.pop()
            continue
        if b in ("note", "") or name.endswith("_label") or name == "hv_unit_hint":
            continue
        typ, keep = pg_type(t, name)
        scale = "S26" if t == "select_one s26" else ("S1" if typ == "yesno" else "")
        if scale == "S26":
            typ = "numeric"
        out.append(row("trl", name, "/".join(path + [name]), reps[-1] if reps else "", typ, scale, keep,
                       str(label).replace("${", "").replace("}", "")[:90] or name))
    return out


def alias(trl_path):
    """trl/... path in the v1.3 block -> the path the v1.2-built CAS form used."""
    p = trl_path.replace("trl/trl_id/trl_id_", "plt/plt_id/plt_id_").replace("trl/trl_id/trl_", "plt/plt_id/plt_")
    return p.replace("trl/", "plt/", 1).replace("/trl_", "/plt_")


def main():
    base = list(csv.DictReader(open(os.path.join(ROOT, "crosswalk_v1.2.csv"), newline="", encoding="utf-8")))
    add = list(csv.DictReader(open(ADD, newline="", encoding="utf-8")))
    known = {r["kobo_path"] for r in base}
    out = list(base)
    # ADM / RSP / PRO / FSN at block paths
    out += [row("adm", "adm_ssv_version", "adm/adm_ssv_version", "", "text", desc="SSV vocabulary version the form was built from (absent = 1.2)"),
            row("adm", "adm_date", "adm/adm_date", "", "date", desc="Data-collection date (defaults to today; back-entered sheets)"),
            row("adm", "adm_audio", "adm/adm_audio", "", "yesno", "S1", desc="Form audio-records answers (flag)"),
            row("adm", "adm_consent_record", "adm/adm_consent_record", "", "yesno", "S1", desc="Consent to audio recording"),
            row("adm", "adm_study_rep", "adm/adm_study_rep", "", "numeric", keep="y", desc="Replicate (block) number"),
            row("adm", "adm_enum_entry", "adm/adm_enum_entry", "", "text", desc="Enumerator ID entry method (scan / manual) - pattern"),
            row("adm", "adm_enum_scan", "adm/adm_enum_scan", "", "text", desc="Enumerator barcode - pattern"),
            row("adm", "adm_enum_typed", "adm/adm_enum_typed", "", "text", desc="Enumerator ID typed - pattern"),
            row("rsp", "rsp_group_size", "rsp/rsp_group_size", "", "numeric", keep="y", desc="Participants in a group discussion"),
            row("pro", "pro_members_n", "pro/pro_members_n", "", "numeric", keep="y", desc="Members of the organization or association"),
            row("pro", "pro_pvam_share_pct", "pro/pro_pvam_share_pct", "", "numeric", keep="y", desc="Share of seed sales that is the focal variety type, %"),
            row("pro", "pro_referral_ok", "pro/pro_referral_ok", "", "yesno", "S1", desc="Agrees to link the study to main clients"),
            row("plt", "plt_stand", "plt/plt_stand", "", "numeric", keep="y", desc="Plants / stand count in the plot"),
            row("plt", "plt_stand", "trl/plt_stand", "", "numeric", keep="y", desc="Plants in the plot, asked in the TRL group (CAS v1.3 form)"),
            row("plt", "plt_observation", "plt/plt_observation", "", "text", desc="General plot observation (enumerator)"),
            row("fsn", "fsn_maize_freq", "fsn/fsn_maize_freq", "", "numeric", "S21", "y", "Frequency of maize consumption (S21)")]
    # TRL native + CAS aliases (aliases directly after their canonical row so COALESCE order is native-first)
    cas_paths = {r["kobo_path"] for r in add if r["module"] == "plt"}
    cas_paths.add("plt/plt_obs/plt_observation")   # block question the CAS form moved into its plt_obs group
    aliased = set()
    for t in trl_rows():
        out.append(t)
        a = alias(t["kobo_path"])
        if a in cas_paths:
            ar = dict(t, kobo_path=a, repeat_group=alias(t["repeat_group"]) if t["repeat_group"] else "",
                      description=t["description"] + " [v1.2 CAS path]")
            out.append(ar)
            aliased.add(a)
    # PVM study variables and anything from CAS not covered above, as they are
    covered = {r["kobo_path"] for r in out}
    for r in add:
        if r["kobo_path"] in covered or r["kobo_path"] in aliased:
            continue
        if r["variable"] == "adm_date":
            continue
        out.append(r)
    seen, final = set(), []
    for r in out:
        if (r["variable"], r["kobo_path"]) in seen:
            continue
        seen.add((r["variable"], r["kobo_path"]))
        final.append(r)
    with open(os.path.join(ROOT, "crosswalk_v1.3.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, COLS)
        w.writeheader()
        w.writerows(final)
    missing = sorted(cas_paths - aliased - covered)
    print(f"crosswalk_v1.3.csv: {len(final)} rows ({len(base)} v1.2 + {len(final) - len(base)} new); "
          f"{len(aliased)} CAS plt/ paths aliased onto trl_; CAS paths left unmapped: {missing or 'none'}")


if __name__ == "__main__":
    main()

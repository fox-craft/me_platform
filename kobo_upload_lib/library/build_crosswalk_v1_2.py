#!/usr/bin/env python3
"""Write vocabulary/v1.2/crosswalk.csv: the pilot crosswalk_v1.3.csv + the v1.2 block variables.

  * rsp_age_band and pro_job_title at their block paths;
  * prg_program, prg_project and prg_kpi (module 27 PRG: programme, project and KPI codes of the platform);
  * every EVT and INV question at its block path, read from the v1.2 blocks.
    The participant repeat evt/evt_participants is listed under module 'evt',
    so generate_views.py builds ssv.v_evt (one row per event) and
    ssv.v_evt_evt_participants (one row per participant, with evt_id joined
    through sub_id), and ssv.v_inv (one row per event's innovation).

The three AID-I / RUNRES forms already in Kobo are not aliased here: they
store one participant per submission and answer labels instead of codes, so
their records are migrated into the v1.2 structure (as the CAS data were for
v1.3) once the data sender has answered the open questions.

Usage (from library/):  python3 build_crosswalk_v1_2.py
"""
import csv
import os

from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB_DIR = os.path.join(HERE, "..", "vocabulary")
BLOCKS = os.path.join(VOCAB_DIR, "v1.2", "library-blocks")
COLS = ["module", "variable", "kobo_path", "repeat_group", "pg_type", "scale", "keep_code", "description"]
SCALED = {"select_one s39": "S39", "select_one s40": "S40"}


def row(mod, var, path, rg, t, scale="", keep="n", desc=""):
    return dict(zip(COLS, [mod, var, path, rg, t, scale, keep, desc]))


def block_rows(fname, module):
    ws = load_workbook(os.path.join(BLOCKS, fname))["survey"]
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
        if b in ("note", "") or name == "evt_part_no":
            continue
        scale, keep = SCALED.get(t, ""), "n"
        if scale or b in ("integer", "decimal"):
            typ, keep = "numeric", "y"
        elif b == "select_multiple":
            typ = "select_multiple"
        elif b == "date":
            typ = "date"
        elif t == "select_one yes_no":
            typ, scale = "yesno", "S1"
        else:
            typ = "text"
        desc = str(label).replace("${", "").replace("}", "").replace("*", "")[:90] or name
        out.append(row(module, name, "/".join(path + [name]), reps[-1] if reps else "", typ, scale, keep, desc))
    return out


def main():
    base = list(csv.DictReader(open(os.path.join(VOCAB_DIR, "pilot", "crosswalk_v1.3.csv"), newline="", encoding="utf-8")))
    out = list(base)
    out += [row("rsp", "rsp_age_band", "rsp/rsp_age_band", "", "numeric", "S39", "y", "Age band, 10-year (S39)"),
            row("pro", "pro_job_title", "pro/pro_job_title", "", "text", desc="Job title or position in the organization")]
    out += block_rows("25_ssv_evt_block.xlsx", "evt")
    out += block_rows("26_ssv_inv_block.xlsx", "inv")
    out += [row("prg", "prg_program", "prg/prg_program", "", "text", desc="Programme code the survey serves (Program.code)"),
            row("prg", "prg_project", "prg/prg_project", "", "text", desc="Project code the survey belongs to (Project.code)"),
            row("prg", "prg_kpi", "prg/prg_kpi", "", "text", desc="KPI code the survey reports on (Kpi.code; PR1 to PR20)")]
    seen, final = set(), []
    for r in out:
        if (r["variable"], r["kobo_path"]) in seen:
            continue
        seen.add((r["variable"], r["kobo_path"]))
        final.append(r)
    with open(os.path.join(VOCAB_DIR, "v1.2", "crosswalk.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, COLS)
        w.writeheader()
        w.writerows(final)
    print(f"vocabulary/v1.2/crosswalk.csv: {len(final)} rows ({len(base)} v1.3 + {len(final) - len(base)} new)")


if __name__ == "__main__":
    main()

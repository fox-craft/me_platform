#!/usr/bin/env python3
"""Put the migrated cassava records (out/cas_*.csv, v1.2 paths) into the shape of
the v1.3 form (cas_from_blocks_v13.xlsx) and check them against it.

    python3 cas_to_v13.py [out_dir] [site_code]

Writes out/v13/: cas_visits.csv, cas_plants.csv, cas_harvest_fractions.csv with
v1.3 question paths (plt/... -> trl/..., adm_mode = field_measurement,
adm_ssv_version = 1.3, adm_adm1 = site_code when given), plots.csv (the
140-plot register for the form's pulldata lookup) and v13_check.txt.

The check: every column is a question path in the v1.3 form; every coded value
is an option of that question's list; repeat columns exist in the repeat.
"""
import csv
import os
import re
import sys

from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.join(HERE, "..", "..", "cas_from_blocks_v13.xlsx")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
SITE = sys.argv[2] if len(sys.argv) > 2 else ""
LEGACY = {"legacy_submission_id", "legacy_index", "start", "end", "today"}
REPEATS = {"cas_plants.csv": "trl/trl_per_plant/trl_plants", "cas_harvest_fractions.csv": "trl/trl_hv/trl_hv_fractions"}


def v13_path(k):
    if k == "plt/plt_stand":
        return "trl/plt_stand"
    if k.startswith("plt/"):
        return "trl/" + k[4:].replace("plt_", "trl_")
    return k


def form_index():
    wb = load_workbook(FORM, read_only=True)
    rows = list(wb["survey"].iter_rows(min_row=2, values_only=True))
    lists = {}
    for r in list(wb["choices"].iter_rows(min_row=2, values_only=True)):
        lists.setdefault(r[0], set()).add(str(r[1]))
    stack, paths = [], {}
    for r in rows:
        t, name = (r[0] or ""), r[1]
        base = t.split()[0] if t else ""
        if base in ("begin_group", "begin_repeat"):
            stack.append(name)
            continue
        if base in ("end_group", "end_repeat"):
            stack.pop()
            continue
        if name:
            lst = t.split()[1] if base in ("select_one", "select_multiple") else None
            paths["/".join(stack + [name])] = (base, lst)
    return paths, lists


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    paths, lists = form_index()
    if SITE:   # deploy_cas_pvam.py --site replaces the form's placeholder site list with this one site
        lists["adm1"] = {SITE}
    v13 = os.path.join(OUT, "v13")
    os.makedirs(v13, exist_ok=True)
    report, problems = [], 0

    visits = []
    for r in read(os.path.join(OUT, "cas_visits.csv")):
        n = {v13_path(k): v for k, v in r.items()}
        n["adm/adm_mode"] = "field_measurement"
        n["adm/adm_ssv_version"] = "1.3"
        if SITE:
            n["adm/adm_adm1"] = SITE
        visits.append(n)
    write(os.path.join(v13, "cas_visits.csv"), visits)

    # columns
    unknown = [k for k in visits[0] if k not in LEGACY and k not in paths]
    report.append(f"visit columns: {len(visits[0])}; not in the v1.3 form: {unknown or 'none'}")
    problems += len(unknown)
    # coded values
    for k in visits[0]:
        if k in paths and paths[k][1]:
            base, lst = paths[k]
            opts = lists.get(lst, set())
            bad = {}
            for r in visits:
                vals = r[k].split() if base == "select_multiple" else ([r[k]] if r[k] else [])
                for x in vals:
                    if x not in opts:
                        bad[x] = bad.get(x, 0) + 1
            if bad:
                problems += 1
                report.append(f"{k}: values not in list '{lst}': {bad}")
    # repeats
    for fname, rpath in REPEATS.items():
        rows = read(os.path.join(OUT, fname))
        write(os.path.join(v13, fname), rows)
        cols = [c for c in rows[0] if c not in LEGACY]
        missing = [c for c in cols if f"{rpath}/{c}" not in paths]
        report.append(f"{fname}: {len(rows)} rows into {rpath}; columns not in the repeat: {missing or 'none'}")
        problems += len(missing)
        for c in cols:
            base, lst = paths.get(f"{rpath}/{c}", (None, None))
            if lst:
                bad = {r[c] for r in rows if r[c] and r[c] not in lists.get(lst, set())}
                if bad:
                    problems += 1
                    report.append(f"{rpath}/{c}: values not in list '{lst}': {sorted(bad)}")
    # plot register
    seen = {}
    for r in visits:
        pid = r["trl/trl_id/trl_plot_id"]
        seen.setdefault(pid, {"plot_id": pid, "country": r["trl/trl_id/trl_country"], "year": r["trl/trl_id/trl_year"],
                              "season": r["trl/trl_id/trl_season"], "crop": r["trl/trl_id/trl_crop"],
                              "plot_number": r["trl/trl_id/trl_plot_number"], "treatment": r["adm/adm_study_arm"],
                              "rep": r["adm/adm_study_rep"], "unique_id": r["trl/trl_id/trl_unique_id"]})
        if seen[pid]["unique_id"] != r["trl/trl_id/trl_unique_id"] or seen[pid]["treatment"] != r["adm/adm_study_arm"]:
            problems += 1
            report.append(f"plot {pid}: register fields differ between visits")
    write(os.path.join(v13, "plots.csv"), sorted(seen.values(), key=lambda x: x["plot_id"]))
    report.append(f"plots.csv: {len(seen)} plots")
    report.append(f"RESULT: {'OK' if not problems else f'{problems} problem(s)'}")
    open(os.path.join(v13, "v13_check.txt"), "w").write("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Check that the Library blocks on a KoboToolbox server match their source XLSForms.

For each block it compares, row by row, what Kobo stored (the asset's content)
with the .xlsx the block was loaded from: question type, name, label, hint,
required, relevant, constraint (+ message), calculation, default,
choice_filter, repeat_count, appearance; and every choice list (name + label).

Usage (from library/, KOBO_URL and KOBO_TOKEN set as for load_library_version.py):
  python3 verify_library_block.py 1.3 ADM          one block
  python3 verify_library_block.py 1.3              every block of v1.3
Exit status 0 when every checked block matches.
"""
import glob
import os
import re
import sys

import requests
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
KOBO_URL = os.environ.get("KOBO_URL", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")
FIELDS = ["type", "name", "label", "hint", "required", "relevant", "constraint", "constraint_message",
          "calculation", "default", "choice_filter", "repeat_count", "appearance"]
CHOICE_FIELDS = ["list_name", "name", "label"]


def norm(v):
    if v is None:
        return ""
    if isinstance(v, list):                       # Kobo stores translated text as a list
        v = v[0] if v else ""
    if isinstance(v, bool):
        return "yes" if v else ""
    v = str(v).strip()
    return {"true": "yes", "false": "", "TRUE": "yes", "FALSE": ""}.get(v, v)


def kobo_type(row):
    t = row.get("type", "")
    if t in ("select_one", "select_multiple") and row.get("select_from_list_name"):
        return f"{t} {row['select_from_list_name']}"
    return {"begin": "begin_group", "end": "end_group"}.get(t, t)


def from_kobo(content):
    survey = []
    for r in content.get("survey", []):
        row = {f: norm(r.get(f)) for f in FIELDS}
        row["type"] = kobo_type(r)
        if row["type"] in ("end_group", "end_repeat"):
            row["name"] = ""                       # end rows carry no name in Kobo
        survey.append(row)
    choices = [{f: norm(c.get(f)) for f in CHOICE_FIELDS} for c in content.get("choices", [])]
    return survey, choices


def from_xlsx(path):
    wb = load_workbook(path, read_only=True)
    def sheet(name, fields):
        rows = list(wb[name].iter_rows(values_only=True))
        head = [str(h or "").split("::")[0] for h in rows[0]]
        out = []
        for r in rows[1:]:
            if not any(r):
                continue
            d = {f: norm(r[head.index(f)]) if f in head else "" for f in fields}
            out.append(d)
        return out
    survey = sheet("survey", FIELDS)
    for row in survey:
        row["type"] = re.sub(r"\s+", " ", row["type"])
        if row["type"] in ("end_group", "end_repeat"):
            row["name"] = ""
    return survey, sheet("choices", CHOICE_FIELDS)


def diff(kind, local, server, key):
    problems = []
    lk = [key(x) for x in local]
    sk = [key(x) for x in server]
    for k in sorted(set(lk) - set(sk)):
        problems.append(f"{kind} missing on the server: {k}")
    for k in sorted(set(sk) - set(lk)):
        problems.append(f"{kind} on the server but not in the file: {k}")
    if not problems and lk != sk:
        problems.append(f"{kind} order differs")
    smap = {key(x): x for x in server}
    for x in local:
        y = smap.get(key(x))
        if y:
            for f, v in x.items():
                if v != y.get(f, ""):
                    problems.append(f"{kind} {key(x)}: {f} differs\n      file:   {v!r}\n      server: {y.get(f, '')!r}")
    return problems


def main():
    if not KOBO_TOKEN or len(sys.argv) < 2:
        raise SystemExit(__doc__)
    version, only = sys.argv[1], {a.upper() for a in sys.argv[2:]}
    folder = os.path.join(HERE, "..", "vocabulary", f"v{version}", "library-blocks")
    s = requests.Session()
    s.headers.update({"Authorization": f"Token {KOBO_TOKEN}", "Accept": "application/json"})
    items = []
    for t in ("block", "question"):
        url = f"{KOBO_URL}/api/v2/assets/?q=asset_type:{t}&limit=200&format=json"
        while url:
            page = s.get(url, timeout=60).json()
            items += page["results"]
            url = page.get("next")
    by_name = {}
    for a in items:
        by_name.setdefault(a["name"], []).append(a)
    failed = 0
    for path in sorted(glob.glob(os.path.join(folder, "*_block.xlsx"))):
        m = re.match(r"(\d\d)_ssv_([a-z]+)_block\.xlsx", os.path.basename(path))
        if not m or (only and m.group(2).upper() not in only):
            continue
        name = f"SSV v{version} · {m.group(1)} {m.group(2).upper()}"
        hits = by_name.get(name, [])
        if len(hits) != 1:
            print(f"FAIL  {name}: {len(hits)} items with this name on the server (expected 1)")
            failed += 1
            continue
        a = s.get(f"{KOBO_URL}/api/v2/assets/{hits[0]['uid']}/?format=json", timeout=60).json()
        ks, kc = from_kobo(a["content"])
        ls, lc = from_xlsx(path)
        qkey = lambda r: (r["type"].split()[0], r["name"]) if r["name"] else (r["type"], "")  # noqa: E731
        named_l = [r for r in ls if r["name"]]
        named_k = [r for r in ks if r["name"]]
        problems = diff("question", named_l, named_k, lambda r: r["name"])
        problems += diff("choice", lc, kc, lambda c: f"{c['list_name']}/{c['name']}")
        nq = sum(1 for r in named_l if r["type"] not in ("begin_group", "begin_repeat"))
        if problems:
            failed += 1
            print(f"FAIL  {name} ({hits[0]['uid']}): {len(problems)} difference(s)")
            for p in problems[:40]:
                print("   ", p)
        else:
            print(f"OK    {name} ({hits[0]['uid']}): {nq} questions and {len(lc)} choices match "
                  f"{os.path.basename(path)}; tags: {a.get('tag_string', '')}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

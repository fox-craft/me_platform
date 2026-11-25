#!/usr/bin/env python3
"""Split each module block in ../library-blocks/ into the items of a KoboToolbox
Library *collection*: one collection per vocabulary module, holding that
module's variables as separate library questions (or small blocks), so form
builders can insert a single variable instead of the whole module.

How a module block is split:
  * each top-level row inside the module group is a unit; a nested group or
    repeat (begin ... end) is one unit;
  * units that reference each other through ${...} (relevant, constraint,
    choice_filter, calculation, ...) are merged, so every item is
    self-contained and validates on its own. Examples: a question and its
    other/specify companion; a yes/no filter and its follow-ups; ADM's
    consent flow;
  * a single-row item becomes a library *question*, anything larger a *block*;
  * each item carries only the choice lists it uses.

Output: ../library-collections/NN_ssv_<module>.json (one per module, read by
load_module_collections.py) and ../library-collections/README.md. Every item
is validated with pyxform on its own.

Usage:  python3 build_module_collections.py      (from the library/ folder;
        run build_all_blocks.py first so the blocks are current)
"""
import glob
import json
import os
import re
import sys
import tempfile
from collections import OrderedDict

from openpyxl import Workbook, load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCKS_DIR = os.path.join(HERE, "..", "library-blocks")
OUT_DIR = os.path.join(HERE, "..", "library-collections")
VOCAB = os.path.join(HERE, "vocabulary_v1.2.json")
VERSION = "v1.2"
REF = re.compile(r"\$\{([A-Za-z_][\w.-]*)\}")
LABEL = "label::English (en)"


def read_sheet(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    head = [h for h in rows[0] if h]
    out = []
    for row in rows[1:]:
        d = OrderedDict((h, row[i]) for i, h in enumerate(head)
                        if i < len(row) and row[i] not in (None, ""))
        if d:
            out.append(d)
    return head, out


def split_units(survey):
    """Top-level units inside the module's outer group."""
    assert survey[0]["type"] == "begin_group" and survey[-1]["type"] == "end_group"
    units, depth, cur = [], 0, []
    for row in survey[1:-1]:
        t = str(row["type"])
        cur.append(row)
        if t.startswith("begin"):
            depth += 1
        elif t.startswith("end"):
            depth -= 1
        if depth == 0:
            units.append(cur)
            cur = []
    assert not cur, "unbalanced groups"
    return units


def merge_dependent(units):
    """Union units connected by ${...} references; keep original order."""
    parent = list(range(len(units)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner = {}
    for i, u in enumerate(units):
        for row in u:
            if row.get("name"):
                owner[row["name"]] = i
    for i, u in enumerate(units):
        for row in u:
            for val in row.values():
                for ref in REF.findall(str(val)):
                    if ref in owner:
                        a, b = find(i), find(owner[ref])
                        parent[max(a, b)] = min(a, b)
    groups = OrderedDict()
    for i, u in enumerate(units):
        groups.setdefault(find(i), []).extend(u)
    return list(groups.values())


def lists_used(rows):
    used = []
    for row in rows:
        parts = str(row["type"]).split()
        if parts[0] in ("select_one", "select_multiple", "rank") and len(parts) > 1:
            used.append(parts[1])
    return used


def item_choices(rows, choices):
    want = set(lists_used(rows))
    # cascading lists filter on columns named after other lists (adm2 has an adm1 column)
    return [c for c in choices if c["list_name"] in want]


def head_row(rows):
    """The variable that names the item: first row that asks something."""
    for row in rows:
        if row["type"] not in ("calculate", "note", "end_group", "end_repeat") \
                and not str(row["type"]).startswith("begin"):
            return row
    return rows[0]


def short(text, n=70):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def describe(rows, module):
    design = len(rows) == 1 and rows[0]["type"] == "note" \
        and str(rows[0].get(LABEL, "")).startswith("[DESIGN REQUIRED]")
    if design:
        var = rows[0]["name"][: -len("_design")]
        name = f"{var} · [DESIGN REQUIRED] {short(rows[0][LABEL].split(':', 1)[1], 60)}"
        return name, ["design-required"], [var]
    head = head_row(rows)
    names = [r["name"] for r in rows if r.get("name") and r["type"] not in ("end_group", "end_repeat")]
    label = head.get(LABEL) or head.get("name")
    name = f"{head['name']} · {short(label)}"
    return name, [], names


def validate(rows, choices):
    wb = Workbook()
    ws = wb.active
    ws.title = "survey"
    cols = list(OrderedDict.fromkeys(k for r in rows for k in r))
    ws.append(cols)
    for r in rows:
        ws.append([r.get(k) for k in cols])
    if choices:
        cs = wb.create_sheet("choices")
        ccols = list(OrderedDict.fromkeys(k for r in choices for k in r))
        cs.append(ccols)
        for r in choices:
            cs.append([r.get(k) for k in ccols])
    st = wb.create_sheet("settings")
    st.append(["form_title", "form_id"])
    st.append(["item", "item"])
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        path = f.name
    try:
        wb.save(path)
        from pyxform.xls2xform import convert
        convert(xlsform=path, validate=False, pretty_print=False)
    finally:
        os.unlink(path)


def main():
    vocab = {m["code"]: m for m in json.load(open(VOCAB))["modules"]}
    os.makedirs(OUT_DIR, exist_ok=True)
    summary, failures = [], 0
    for path in sorted(glob.glob(os.path.join(BLOCKS_DIR, "[0-9][0-9]_ssv_*_block.xlsx"))):
        stem = os.path.basename(path)[: -len("_block.xlsx")]          # 01_ssv_adm
        num, code = stem.split("_")[0], stem.split("_")[2].upper()
        mod = vocab[code]
        wb = load_workbook(path)
        _, survey = read_sheet(wb, "survey")
        _, choices = read_sheet(wb, "choices") if "choices" in wb.sheetnames else ([], [])
        items = []
        for rows in merge_dependent(split_units(survey)):
            name, extra_tags, var_names = describe(rows, code)
            ch = item_choices(rows, choices)
            try:
                validate(rows, ch)
            except Exception as e:  # noqa: BLE001 - report every failure, then exit non-zero
                failures += 1
                print(f"FAIL {stem} {name}: {str(e)[:300]}")
            kind = "question" if len(rows) == 1 else "block"
            items.append(OrderedDict(
                kind=kind, name=name, variables=var_names,
                tags=["ssv", f"ssv-{VERSION}", f"ssv-{code.lower()}"] + extra_tags,
                survey=rows, choices=ch,
            ))
        coll = OrderedDict(
            name=f"SSV {VERSION} · {num} {code} — {mod['title']}",
            module=code, order=int(num), prefix=mod["prefix"],
            description=(f"Standardized Survey Vocabulary {VERSION}, Module {code} "
                         f"({mod['title']}). One library item per variable; items "
                         f"whose questions depend on each other are kept together "
                         f"as a block. Generated from library-blocks/{stem}_block.xlsx."),
            items=items,
        )
        with open(os.path.join(OUT_DIR, f"{stem}.json"), "w") as f:
            json.dump(coll, f, ensure_ascii=False, indent=1, default=str)
        nq = sum(i["kind"] == "question" for i in items)
        nd = sum("design-required" in i["tags"] for i in items)
        summary.append((num, code, mod["title"], f"{stem}.json", len(items), nq, len(items) - nq, nd))
        print(f"{stem}: {len(items)} items ({nq} questions, {len(items) - nq} blocks, {nd} design-required)")

    with open(os.path.join(OUT_DIR, "README.md"), "w") as f:
        f.write(f"""# Library collections — Standardized Survey Vocabulary {VERSION}

One KoboToolbox Library **collection** per vocabulary module. Each collection holds the module's
variables as separate library items, so a form builder can add one variable (Add from Library)
instead of the whole module block in `../library-blocks/`.

Generated by `library/build_module_collections.py` from the module blocks; do not edit by hand.
Load into KoboToolbox with `library/load_module_collections.py` (see `library/README.md`).

Items whose questions reference each other (a question and its other/specify text, a filter and
its follow-ups, the ADM consent flow) are kept together as one **block**, so every item validates
on its own. Single questions are library **questions**. `[DESIGN REQUIRED]` notes are kept as
items, tagged `design-required`. Every item is tagged `ssv`, `ssv-{VERSION}` and `ssv-<module>`.

| # | Module | File | Items | Questions | Blocks | Design required |
|---|---|---|---|---|---|---|
""")
        for num, code, title, fn, n, nq, nb, nd in summary:
            f.write(f"| {int(num)} | {code} — {title} | `{fn}` | {n} | {nq} | {nb} | {nd} |\n")
        tot = [sum(s[i] for s in summary) for i in (4, 5, 6, 7)]
        f.write(f"| | **Total** | | **{tot[0]}** | **{tot[1]}** | **{tot[2]}** | **{tot[3]}** |\n")
    print(f"{len(summary)} collections, {sum(s[4] for s in summary)} items, {failures} validation failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

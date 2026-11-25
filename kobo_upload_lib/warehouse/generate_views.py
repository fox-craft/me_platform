#!/usr/bin/env python3
"""
generate_views.py — turn the machine-readable crosswalk into PostgreSQL views.

Reads crosswalk.csv (module, variable, kobo_path, repeat_group, pg_type, scale,
keep_code, description) and emits DROP VIEW IF EXISTS + CREATE VIEW statements
(a drop rather than CREATE OR REPLACE, so a view whose columns change can be
rebuilt; it fails, rather than cascades, if another view depends on it):

  * one view per module        -> ssv.v_<module>          (non-repeat variables)
  * one view per repeat group  -> ssv.v_<module>_<repeat> (one row per instance)

A module view returns only submissions that hold at least one of the module's
paths (any non-null value), so a form that doesn't use the module adds no empty
rows: count(*) on ssv.v_evt counts events, not every submission. Repeat views
already return one row per repeat instance only.

Every view carries the universal spine (asset_uid, survey_code, sub_id,
rsp_key, submitted_at, interviewed_at) so module views join and filter
uniformly. Date KPIs and trends by interviewed_at: submitted_at is the upload.

pg_type -> extraction expression:
  text            ssv.txt(data, path)
  numeric         ssv.num(data, path)        (reserved codes -> NULL)
  yesno           ssv.yn(data, path)
  select_multiple ssv.multi(data, path)      (text[])
  date            ssv.txt(data, path)::date  (ISO dates are immutable-safe)
  timestamptz     ssv.ts_utc(ssv.txt(data, path))

keep_code = y adds a companion <variable>_code column carrying -97/-98/-99.

Multiple rows with the same (module, variable) but different kobo_paths are
merged into one COALESCE(...) column — this is how legacy or defective paths
are mapped onto a canonical variable without touching deployed forms (e.g. a
form that shipped 'use/use_frequency' instead of 'use/use_freq'). The first
row's pg_type/keep_code govern; paths coalesce in file order.

Usage:
  python3 generate_views.py crosswalk.csv > views.sql
  psql "$PG_DSN" -f views.sql

Regenerate and re-apply whenever the crosswalk grows — views are replaced in
place and the raw table is never rewritten.
"""
import csv
import sys
from collections import defaultdict

SPINE = (
    "  s.asset_uid,\n"
    "  a.survey_code,\n"
    "  s.sub_id,\n"
    "  s.rsp_key,\n"
    "  s.submitted_at,\n"
    "  s.interviewed_at"
)

EXPR = {
    "text":            "ssv.txt({d}, '{p}')",
    "numeric":         "ssv.num({d}, '{p}')",
    "yesno":           "ssv.yn({d}, '{p}')",
    "select_multiple": "ssv.multi({d}, '{p}')",
    "date":            "ssv.txt({d}, '{p}')::date",
    "timestamptz":     "ssv.ts_utc(ssv.txt({d}, '{p}'))",
}


def ident(name: str) -> str:
    """Conservative identifier sanitizer (snake_case expected)."""
    out = "".join(c if (c.isalnum() or c == "_") else "_" for c in name.lower())
    if not out or not (out[0].isalpha() or out[0] == "_"):
        out = "_" + out
    return out


def col_sql(rows: list[dict], data_expr: str) -> list[str]:
    """Emit the column(s) for one canonical variable; multiple rows = multiple
    source paths merged with COALESCE (first row's pg_type/keep_code govern)."""
    head = rows[0]
    t = head["pg_type"].strip() or "text"
    if t not in EXPR:
        sys.exit(f"crosswalk error: unknown pg_type '{t}' for {head['variable']}")
    paths = [r["kobo_path"].strip() for r in rows]
    exprs = [EXPR[t].format(d=data_expr, p=p) for p in paths]
    value = exprs[0] if len(exprs) == 1 else "coalesce(" + ", ".join(exprs) + ")"
    cols = [f"  {value} AS {ident(head['variable'])}"]
    if head.get("keep_code", "").strip().lower() == "y":
        codes = [f"ssv.code({data_expr}, '{p}')" for p in paths]
        code = codes[0] if len(codes) == 1 else "coalesce(" + ", ".join(codes) + ")"
        cols.append(f"  {code} AS {ident(head['variable'])}_code")
    return cols


def presence_filter(rows: list[dict]) -> str:
    """WHERE clause keeping submissions with a value at any of the module's
    paths. num_nonnulls takes at most 100 arguments, so long modules are
    split into chunks and summed."""
    paths = list(dict.fromkeys(r["kobo_path"].strip() for r in rows))
    exprs = [f"ssv.txt(s.data, '{p}')" for p in paths]
    chunks = [exprs[i:i + 90] for i in range(0, len(exprs), 90)]
    calls = ["num_nonnulls(\n    " + ",\n    ".join(c) + ")" for c in chunks]
    return "WHERE " + "\n    + ".join(calls) + " > 0;"


def group_by_variable(rows: list[dict]) -> list[list[dict]]:
    """Preserve file order; merge rows sharing a variable name."""
    order, buckets = [], {}
    for r in rows:
        key = ident(r["variable"])
        if key not in buckets:
            buckets[key] = []
            order.append(key)
        buckets[key].append(r)
    return [buckets[k] for k in order]


def main() -> None:
    src = sys.argv[1] if len(sys.argv) > 1 else "crosswalk.csv"
    with open(src, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("variable", "").strip()]

    plain = defaultdict(list)    # module -> rows (repeat_group empty)
    repeats = defaultdict(list)  # (module, repeat_group) -> rows
    for r in rows:
        rg = (r.get("repeat_group") or "").strip()
        if rg:
            repeats[(r["module"].strip(), rg)].append(r)
        else:
            plain[r["module"].strip()].append(r)

    out = [
        "-- Generated by generate_views.py — do not edit by hand.",
        f"-- Source crosswalk: {src}",
        "",
    ]

    for module, mrows in plain.items():
        cols = []
        for group in group_by_variable(mrows):
            cols.extend(col_sql(group, "s.data"))
        out.append(f"DROP VIEW IF EXISTS ssv.v_{ident(module)};")
        out.append(f"CREATE VIEW ssv.v_{ident(module)} AS")
        out.append("SELECT")
        out.append(",\n".join([SPINE] + cols))
        out.append("FROM kobo.submission s")
        out.append("JOIN kobo.asset a USING (asset_uid)")
        out.append(presence_filter(mrows))
        out.append("")

    for (module, rg), rrows in repeats.items():
        rg_name = ident(rg.split("/")[-1])
        view = f"ssv.v_{ident(module)}_{rg_name}"
        cols = []
        for group in group_by_variable(rrows):
            # inside a repeat instance the API keys keep the full path prefix
            cols.extend(col_sql(group, "inst.elem"))
        out.append(f"DROP VIEW IF EXISTS {view};")
        out.append(f"CREATE VIEW {view} AS")
        out.append("SELECT")
        out.append(",\n".join([SPINE, "  inst.idx AS repeat_index"] + cols))
        out.append("FROM kobo.submission s")
        out.append("JOIN kobo.asset a USING (asset_uid),")
        out.append("LATERAL (")
        out.append("  SELECT elem, ordinality AS idx")
        out.append("  FROM jsonb_array_elements(")
        out.append(f"         coalesce(s.data -> '{rg}',")
        out.append(f"                  s.data #> string_to_array('{rg}', '/'),")
        out.append("                  '[]'::jsonb)")
        out.append("       ) WITH ORDINALITY AS t(elem, ordinality)")
        out.append(") inst;")
        out.append("")

    print("\n".join(out))


if __name__ == "__main__":
    main()

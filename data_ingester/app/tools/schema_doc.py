#!/usr/bin/env python3
"""Rewrite Part B of docs/DATABASE-SCHEMA.md from the catalogue of the database
in PG_DSN (build one first: make migrate). Used by `make schema-doc`."""
import os, re, sys
import psycopg
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOC = os.path.join(ROOT, "docs", "DATABASE-SCHEMA.md")
SCHEMAS = ["org", "stg", "kobo", "ssv", "pub", "feed", "kpi", "auth", "mart"]
MARK = "## Part B — Reference (generated from the catalogue)"

def render(cur):
    out = []
    def q(sql, *a):
        cur.execute(sql, a); return cur.fetchall()
    for s in SCHEMAS:
        out.append(f"\n### Schema `{s}`\n")
        for name, kind in q("""select c.relname, c.relkind from pg_class c join pg_namespace n on n.oid=c.relnamespace
                               where n.nspname=%s and c.relkind in ('r','v') order by c.relkind desc, c.relname""", s):
            full = f"{s}.{name}"
            if kind == "r":
                cols = q("""select a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull, pg_get_expr(d.adbin, d.adrelid), a.attgenerated <> ''
                            from pg_attribute a left join pg_attrdef d on d.adrelid=a.attrelid and d.adnum=a.attnum
                            where a.attrelid=%s::regclass and a.attnum>0 and not a.attisdropped order by a.attnum""", full)
                cons = q("select contype, pg_get_constraintdef(oid) from pg_constraint where conrelid=%s::regclass order by contype, conname", full)
                idx = q("select indexdef from pg_indexes where schemaname=%s and tablename=%s and indexdef not like '%%_pkey%%' order by indexname", s, name)
                out += [f"\n#### `{full}`\n", "| Column | Type | Null | Default / generated |", "|---|---|---|---|"]
                for cn, ct, nn, de, gen in cols:
                    d = (("generated: " if gen else "") + (de or "")).replace("|", "\\|")
                    if len(d) > 70: d = d[:67] + "…"
                    out.append(f"| `{cn}` | {ct} | {'no' if nn else 'yes'} | {d} |")
                bits = []
                for t, c in cons:
                    if t == "p": bits.append("PK " + c.replace("PRIMARY KEY ", ""))
                    elif t == "f": bits.append("FK " + c.replace("FOREIGN KEY ", "").replace(" REFERENCES ", " → "))
                    elif t in "cux":
                        c2 = re.sub(r"\s+", " ", c); bits.append(c2 if len(c2) <= 120 else c2[:117] + "…")
                for (i,) in idx:
                    m = re.search(r"USING (\w+ \(.*\))(.*)$", i); bits.append("index " + (m.group(1) + m.group(2) if m else i))
                if bits: out.append("\nConstraints and indexes: " + "; ".join(b.replace("|", "\\|") for b in bits))
            else:
                cols = q("select a.attname, format_type(a.atttypid, a.atttypmod) from pg_attribute a where a.attrelid=%s::regclass and a.attnum>0 and not a.attisdropped order by a.attnum", full)
                out += [f"\n#### `{full}` (view)\n", ", ".join(f"`{c}` {t}" for c, t in cols)]
    return "\n".join(out) + "\n"

def main():
    dsn = os.environ.get("PG_DSN") or sys.exit("PG_DSN not set")
    with psycopg.connect(dsn) as conn, conn.cursor() as cur:
        body = render(cur)
    doc = open(DOC, encoding="utf-8").read()
    head, _, tail = doc.partition(MARK)
    # keep the functions line that follows the marker
    funcs = tail.split("\n### Schema", 1)[0]
    open(DOC, "w", encoding="utf-8").write(head + MARK + funcs + body)
    print("rewrote Part B of", DOC)

if __name__ == "__main__":
    main()

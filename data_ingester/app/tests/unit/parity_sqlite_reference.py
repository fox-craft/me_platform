#!/usr/bin/env python3
"""Reference check for the D1 schema and the KPI SQL, runnable with nothing but
Python's sqlite3: applies migrations/0001_init.sql to an in-memory database,
loads the fixtures the way the Worker's pull/parse step must (the mapping in
specs/03-pull-and-parse.md), loads the author matches the PostgreSQL PoC
produced (fixtures/author_match_pg.csv), and compares KPI values, FTE-years,
data status and the cross-program figures against fixtures/expected.json.

    python3 tools/parity_sqlite.py          # prints OK or the first differences

Claude Code: the parse functions here (norm, initials, parse_record) are the
reference for src/parse.ts; the parity test in tests/ must reproduce this
comparison against the real D1 (wrangler dev / miniflare).
"""
import csv
import glob
import json
import os
import sqlite3
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, "fixtures")
OWNER = "test-user"
IITA_PREF = "International Institute of Tropical Agriculture"


# ------------------------------------------------- name normalisation (spec 04)
def norm(t):
    t = unicodedata.normalize("NFKD", t or "")
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in t).split())


def initials(given):
    return "".join(w[0] for w in norm(given).split())


# ----------------------------------------------------- record parsing (spec 03)
def flatten(rec):
    sd = rec["static_data"]["summary"]
    ids = {i["type"]: i["value"] for i in rec.get("dynamic_data", {}).get("cluster_related", {}).get("identifiers", {}).get("identifier", [])}
    titles = {t["type"]: t["content"] for t in sd["titles"]["title"]}
    return {
        "doi": ids.get("doi"), "issn": ids.get("issn"), "eissn": ids.get("eissn"),
        "pub_year": int(sd["pub_info"]["pubyear"]), "early_year": sd["pub_info"].get("early_access_year"),
        "journal": titles.get("source"), "title": titles.get("item"),
        "doc_type": (sd.get("doctypes", {}).get("doctype") or [None])[0],
        "indices": json.dumps([e["value"] for e in sd.get("EWUID", {}).get("edition", [])]),
    }


def parse_authors(rec):
    sd = rec["static_data"]
    addrs = {}
    for ad in sd.get("fullrecord_metadata", {}).get("addresses", {}).get("address_name", []):
        spec = ad["address_spec"]
        orgs = spec.get("organizations", {}).get("organization", [])
        addrs[str(spec["addr_no"])] = {
            "full_address": spec.get("full_address"), "city": spec.get("city"), "country": spec.get("country"),
            "is_iita": any(o.get("pref") == "Y" and IITA_PREF.lower() in o.get("content", "").lower() for o in orgs),
        }
    rows = []
    for a in sd["summary"]["names"]["name"]:
        if a.get("role") != "author":
            continue
        name = a.get("full_name") or a.get("wos_standard") or ""
        sur, _, giv = name.partition(",")
        ad = addrs.get(str(a.get("addr_no")), {})
        rows.append({
            "seq": int(a["seq_no"]), "wos_standard": a.get("wos_standard"), "full_name": a.get("full_name"),
            "surname_n": norm(sur), "given_n": norm(giv), "initials": initials(giv),
            "orcid": a.get("orcid_id"), "researcher_id": a.get("r_id"),
            "email": (a.get("email_addr") or "").lower() or None, "wos_author_cluster": a.get("daisng_id"),
            "addr_no": a.get("addr_no"), "full_address": ad.get("full_address"), "city": ad.get("city"),
            "country": ad.get("country"), "is_iita": 1 if ad.get("is_iita") else 0,
        })
    return rows


# --------------------------------------------------------------------- load --
def load(db):
    db.executescript(open(os.path.join(ROOT, "migrations", "0001_init.sql")).read())
    db.executescript(open(os.path.join(FX, "seed_registry.sql")).read().replace("{OWNER}", OWNER))
    with open(os.path.join(FX, "hr", "staff.csv"), newline="") as f:
        for r in csv.DictReader(f):
            emails = json.dumps([e.strip().lower() for e in r["emails"].strip("{}").split(",") if e.strip()])
            db.execute("INSERT INTO staff VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (OWNER, r["staff_id"], r["surname"], r["given_names"], r["sex"], 1 if r["is_irs"] == "True" else 0,
                        r["station"], r["employed_from"], r["employed_to"] or None, r["orcid"] or None, r["researcher_id"] or None,
                        emails, norm(r["surname"]), initials(r["given_names"])))
    with open(os.path.join(FX, "hr", "staff_assignment.csv"), newline="") as f:
        for r in csv.DictReader(f):
            db.execute("INSERT INTO staff_assignment VALUES (?,?,?,?,?,?,?)",
                       (OWNER, r["staff_id"], r["program_id"], r["project_id"] or None, r["from_date"], r["to_date"] or None, float(r["fte"])))
    with open(os.path.join(FX, "jcr", "journal_metric.csv"), newline="") as f:
        for r in csv.DictReader(f):
            db.execute("INSERT INTO journal_metric VALUES (?,?,?,?,?,?,?)",
                       (OWNER, r["issn"], int(r["jcr_year"]), r["journal"], float(r["jif"]) if r["jif"] else None, r["quartile"], r["category"]))
    n = 0
    for page in sorted(glob.glob(os.path.join(FX, "wos", "page-*.json"))):
        for rec in json.load(open(page))["records"]:
            fl = flatten(rec)
            db.execute("INSERT INTO pub_record (owner_sub, wos_uid, data, doi, issn, eissn, pub_year, early_year, journal, title, doc_type, indices) "
                       "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                       (OWNER, rec["UID"], json.dumps(rec), fl["doi"], fl["issn"], fl["eissn"], fl["pub_year"], fl["early_year"],
                        fl["journal"], fl["title"], fl["doc_type"], fl["indices"]))
            for a in parse_authors(rec):
                db.execute("INSERT INTO paper_author VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (OWNER, rec["UID"], a["seq"], fl["pub_year"], a["wos_standard"], a["full_name"], a["surname_n"], a["given_n"],
                            a["initials"], a["orcid"], a["researcher_id"], a["email"], a["wos_author_cluster"], a["addr_no"],
                            a["full_address"], a["city"], a["country"], a["is_iita"]))
            n += 1
    with open(os.path.join(FX, "answer_key.csv"), newline="") as f:
        for r in csv.DictReader(f):
            db.execute("INSERT INTO answer_key VALUES (?,?,?,?,?)", (OWNER, r["wos_uid"], int(r["seq"]), r["staff_id"] or None, r["defect"]))
    with open(os.path.join(FX, "author_match_pg.csv"), newline="") as f:
        for r in csv.DictReader(f):
            db.execute("INSERT INTO author_match (owner_sub, wos_uid, seq, staff_id, method, confidence, decided_by) VALUES (?,?,?,?,?,?,?)",
                       (OWNER, r["wos_uid"], int(r["seq"]), r["staff_id"], r["method"], float(r["confidence"]), "parity"))
    # the eight not_staff decisions, so data_status matches the reviewed state
    db.execute("""INSERT INTO review_queue (owner_sub, wos_uid, seq, raw_name, candidates, reason, status)
                  SELECT ?, k.wos_uid, k.seq, 'Mensah, Kofi', '[]', 'no_candidate', 'not_staff'
                  FROM answer_key k WHERE k.owner_sub = ? AND k.staff_id IS NULL""", (OWNER, OWNER))
    db.commit()
    return n


def compare(db, exp):
    diffs = []
    q = lambda sql, *p: db.execute(sql, p).fetchall()
    # corpus
    n = q("SELECT count(*) FROM pub_record WHERE owner_sub=?", OWNER)[0][0]
    if n != exp["corpus"]["records"]:
        diffs.append(f"records {n} != {exp['corpus']['records']}")
    n = q("SELECT count(*) FROM paper_author WHERE owner_sub=? AND is_iita=1", OWNER)[0][0]
    if n != exp["corpus"]["author_positions_iita"]:
        diffs.append(f"iita positions {n} != {exp['corpus']['author_positions_iita']}")
    # kpi values
    got = {(r[0], r[1], r[2], r[3], r[4]): (r[5], r[6], r[7], r[8], r[9]) for r in
           q("SELECT level, program_id, project_id, year, kpi_id, numerator, denominator, value, target, status FROM kpi_dashboard WHERE owner_sub=?", OWNER)}
    for e in exp["kpi_values"]:
        key = (e["level"], e["program_id"], e["project_id"], e["year"], e["kpi_id"])
        g = got.get(key)
        if g is None:
            diffs.append(f"missing kpi row {key}"); continue
        for i, f in enumerate(["numerator", "denominator", "value", "target", "status"]):
            a, b = g[i], e[f]
            if isinstance(b, float) and a is not None:
                if abs(float(a) - b) > 0.011:
                    diffs.append(f"{key} {f}: {a} != {b}")
            elif (a is None) != (b is None) or (a is not None and str(a) != str(b)):
                diffs.append(f"{key} {f}: {a} != {b}")
    if len(got) != len(exp["kpi_values"]):
        diffs.append(f"kpi row count {len(got)} != {len(exp['kpi_values'])}")
    # fte
    got = {(r[0], r[1], r[2], r[3]): r[4] for r in q("SELECT level, program_id, project_id, year, fte_years FROM irs_fte WHERE owner_sub=? AND year BETWEEN 2021 AND 2025", OWNER)}
    for e in exp["irs_fte"]:
        g = got.get((e["level"], e["program_id"], e["project_id"], e["year"]))
        if g is None or abs(g - e["fte_years"]) > 0.011:
            diffs.append(f"fte {e}: got {g}")
    # data status
    got = {r[0]: r[1:] for r in q("SELECT year, papers_retrieved, papers_without_matched_author, iita_authors_unmatched, papers_unattributed_to_program, papers_without_jif, papers_by_former_staff FROM data_status WHERE owner_sub=?", OWNER)}
    for e in exp["data_status"]:
        g = got.get(e["year"])
        want = (e["papers_retrieved"], e["papers_without_matched_author"], e["iita_authors_unmatched"], e["papers_unattributed_to_program"], e["papers_without_jif"], e["papers_by_former_staff"])
        if g != want:
            diffs.append(f"data_status {e['year']}: {g} != {want}")
    # transfer and former staff
    got = q("SELECT year, program_id, count(DISTINCT wos_uid) FROM kpi_base WHERE owner_sub=? AND staff_id='S08' GROUP BY 1,2 ORDER BY 1,2", OWNER)
    want = [(e["year"], e["program_id"], e["papers"]) for e in exp["transfer_S08"]]
    if [tuple(r) for r in got] != want:
        diffs.append(f"transfer: {got} != {want}")
    return diffs


def main():
    exp = json.load(open(os.path.join(FX, "expected.json")))
    db = sqlite3.connect(":memory:")
    n = load(db)
    diffs = compare(db, exp)
    print(f"loaded {n} records into SQLite {sqlite3.sqlite_version}")
    if diffs:
        print("DIFFERENCES:")
        for d in diffs[:40]:
            print("  ", d)
        sys.exit(1)
    print("OK — KPI 1-3, FTE-years, data status and attribution match expected.json")


if __name__ == "__main__":
    main()

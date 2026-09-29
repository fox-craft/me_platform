#!/usr/bin/env python3
"""Match IITA-affiliated author positions to staff records — the tiers of the
design note, as code.

    python3 match_authors.py                     # run tiers 0-3, queue the rest
    python3 match_authors.py --apply decisions.csv   # apply human decisions (tier 4)
    python3 match_authors.py --report            # precision / recall vs pub.answer_key

Environment: PG_DSN (default postgresql://localhost/ssv_test).

Scope: only author positions whose linked address is IITA (paper_author.is_iita)
and only staff employed within a window of the publication year. Already
matched positions are skipped, so the script is safe to re-run after every
pull. Every accepted link is written to pub.author_match with its method and
confidence; everything else goes to pub.review_queue with ranked candidates.

Tiers
  0  orcid / researcher_id equality                             confidence 1.00
  1  reprint e-mail equals a registry e-mail                    1.00
  2  normalised surname equal (or a confirmed alias) AND initials
     prefix-compatible AND exactly one such staff member         0.95
  3  candidates by surname similarity (Jaro-Winkler >= 0.90) or
     swapped order, initials compatible; scored with evidence:
     duty station = paper city, co-authors already matched to the
     same program, employment overlap. Accepted if best >= 0.85
     and margin over the runner-up >= 0.15                       score
  4  review queue (a person decides; --apply writes the result)
"""
import argparse
import csv
import json
import os
import sys
import unicodedata
from datetime import date

import psycopg

from me_platform import db  # seam: connection settings live in one place
DSN = db.dsn()
ME = "match_authors.py"
T3_ACCEPT, T3_MARGIN, JW_MIN = 0.85, 0.15, 0.90


# ------------------------------------------------------------- string tools --
def norm(t):
    t = unicodedata.normalize("NFKD", t or "")
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).lower()
    return " ".join("".join(ch if ch.isalnum() else " " for ch in t).split())


def compact(t):
    return t.replace(" ", "")


def initials(given):
    return "".join(w[0] for w in norm(given).split())


def compatible(paper_initials, staff_initials):
    """Paper initials must be a prefix-compatible subset of the staff initials:
    'h' ~ 'hez', 'he' ~ 'hez', 'hz' ~ 'hez' (subsequence), 'hk' !~ 'hez'.
    An empty paper initial is compatible with anything."""
    if not paper_initials:
        return True
    if paper_initials[0] != staff_initials[:1]:
        return False
    it = iter(staff_initials)
    return all(ch in it for ch in paper_initials)


def jaro_winkler(a, b):
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if not la or not lb:
        return 0.0
    win = max(la, lb) // 2 - 1
    ma, mb = [False] * la, [False] * lb
    m = 0
    for i in range(la):
        lo, hi = max(0, i - win), min(lb, i + win + 1)
        for j in range(lo, hi):
            if not mb[j] and a[i] == b[j]:
                ma[i] = mb[j] = True
                m += 1
                break
    if m == 0:
        return 0.0
    t, k = 0, 0
    for i in range(la):
        if ma[i]:
            while not mb[k]:
                k += 1
            if a[i] != b[k]:
                t += 1
            k += 1
    jaro = (m / la + m / lb + (m - t / 2) / m) / 3
    prefix = 0
    for x, y in zip(a, b):
        if x != y or prefix == 4:
            break
        prefix += 1
    return jaro + prefix * 0.1 * (1 - jaro)


# ------------------------------------------------------------------ loading --
def load_staff(cur):
    cur.execute("""SELECT staff_id, surname, given_names, station, employed_from, employed_to, orcid, researcher_id, emails
                   FROM org.staff""")
    staff = []
    for sid, sur, giv, station, efrom, eto, orcid, rid, emails in cur.fetchall():
        staff.append({"staff_id": sid, "surname_n": norm(sur), "given_n": norm(giv), "initials": initials(giv),
                      "station": norm(station), "from": efrom, "to": eto, "orcid": orcid, "rid": rid,
                      "emails": {e.lower() for e in (emails or [])}, "aliases": set()})
    cur.execute("SELECT staff_id, alias_surname_n, alias_initials FROM org.staff_alias")
    by = {s["staff_id"]: s for s in staff}
    for sid, asur, aini in cur.fetchall():
        by[sid]["aliases"].add((asur, aini))
    return staff


def employed_around(s, year):
    """Staff employed within [year-1, year+2]: papers appear after the work."""
    lo, hi = date(year - 1, 1, 1), date(year + 2, 12, 31)
    return s["from"] <= hi and (s["to"] is None or s["to"] >= lo)


def load_positions(cur):
    cur.execute("""SELECT pa.wos_uid, pa.seq, pa.pub_year, pa.wos_standard, pa.full_name, pa.surname_n, pa.given_n,
                          pa.initials, pa.orcid, pa.researcher_id, pa.email, pa.city, pa.full_address
                   FROM pub.paper_author pa
                   LEFT JOIN pub.author_match m USING (wos_uid, seq)
                   LEFT JOIN pub.review_queue q ON q.wos_uid = pa.wos_uid AND q.seq = pa.seq AND q.status <> 'open'
                   WHERE pa.is_iita AND m.wos_uid IS NULL AND q.wos_uid IS NULL
                   ORDER BY pa.wos_uid, pa.seq""")
    cols = ["wos_uid", "seq", "year", "wos_standard", "full_name", "surname_n", "given_n", "initials",
            "orcid", "rid", "email", "city", "address"]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def program_of(cur, staff_id, year):
    cur.execute("""SELECT program_id FROM org.staff_assignment
                   WHERE staff_id = %s AND make_date(%s, 7, 1) BETWEEN from_date AND coalesce(to_date, DATE '9999-12-31')
                   LIMIT 1""", (staff_id, year))
    r = cur.fetchone()
    return r[0] if r else None


# --------------------------------------------------------------------- tiers --
def tier0(pos, staff):
    for s in staff:
        if pos["orcid"] and s["orcid"] and pos["orcid"] == s["orcid"]:
            return s, "orcid"
        if pos["rid"] and s["rid"] and pos["rid"] == s["rid"]:
            return s, "researcher_id"
    return None, None


def tier1(pos, staff):
    if not pos["email"]:
        return None
    for s in staff:
        if pos["email"] in s["emails"]:
            return s
    return None


def tier2(pos, staff):
    """Exact normalised surname (or alias) + compatible initials, employed around the year."""
    hits = []
    for s in staff:
        if not employed_around(s, pos["year"]):
            continue
        # hyphenated / two-word surnames: WoS drops the hyphen in the standard form
        if compact(s["surname_n"]) == compact(pos["surname_n"]) and compatible(pos["initials"], s["initials"]):
            hits.append((s, "exact"))
        elif any(asur == pos["surname_n"] and compatible(pos["initials"], aini or s["initials"]) for asur, aini in s["aliases"]):
            hits.append((s, "alias"))
    return hits


def tier3(cur, pos, staff, matched_programs):
    """Fuzzy candidates with evidence scores. Returns candidates sorted best first."""
    cands = []
    for s in staff:
        if not employed_around(s, pos["year"]):
            continue
        # surname similarity, or the paper wrote given name as surname
        jw = jaro_winkler(pos["surname_n"], s["surname_n"])
        swapped = pos["surname_n"] == s["given_n"] or pos["surname_n"] in s["given_n"].split()
        ini_ok = compatible(pos["initials"], s["initials"])
        swap_ini_ok = swapped and compatible(pos["initials"], initials(s["surname_n"]))
        if not ((jw >= JW_MIN and ini_ok) or swap_ini_ok):
            continue
        why = []
        score = 0.55 * (jw if not swapped else 1.0)
        why.append(f"surname jw={jw:.2f}" if not swapped else "order swapped")
        if s["station"] and pos["city"] and norm(pos["city"]) == s["station"]:
            score += 0.20; why.append("station=city")
        prog = program_of(cur, s["staff_id"], pos["year"])
        if prog and prog in matched_programs:
            score += 0.15; why.append(f"co-authors in {prog}")
        if s["from"].year <= pos["year"] and (s["to"] is None or s["to"].year >= pos["year"]):
            score += 0.10; why.append("employed that year")
        cands.append({"staff_id": s["staff_id"], "score": round(min(score, 1.0), 2), "why": ", ".join(why)})
    cands.sort(key=lambda c: -c["score"])
    return cands


# ------------------------------------------------------------------- driver --
def write_match(cur, pos, staff_id, method, conf, note=None, who=ME):
    cur.execute("""INSERT INTO pub.author_match (wos_uid, seq, staff_id, method, confidence, decided_by, note)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (wos_uid, seq) DO UPDATE SET staff_id = EXCLUDED.staff_id, method = EXCLUDED.method,
                     confidence = EXCLUDED.confidence, decided_by = EXCLUDED.decided_by, decided_at = now(), note = EXCLUDED.note""",
                (pos["wos_uid"], pos["seq"], staff_id, method, conf, who, note))
    cur.execute("UPDATE pub.review_queue SET status = 'matched' WHERE wos_uid = %s AND seq = %s", (pos["wos_uid"], pos["seq"]))


def queue(cur, pos, cands, reason):
    cur.execute("""INSERT INTO pub.review_queue (wos_uid, seq, raw_name, affiliation, candidates, reason)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT (wos_uid, seq) DO UPDATE SET candidates = EXCLUDED.candidates, reason = EXCLUDED.reason, queued_at = now()""",
                (pos["wos_uid"], pos["seq"], pos["full_name"] or pos["wos_standard"], pos["address"], json.dumps(cands), reason))


def run(conn):
    cur = conn.cursor()
    staff = load_staff(cur)
    positions = load_positions(cur)
    counts = {"orcid": 0, "researcher_id": 0, "email": 0, "exact": 0, "alias": 0, "fuzzy": 0, "queued": 0}
    # two passes: identifier/exact tiers first so tier 3 can use co-author programs as evidence
    pending = []
    for pos in positions:
        s, method = tier0(pos, staff)
        if s:
            write_match(cur, pos, s["staff_id"], method, 1.0); counts[method] += 1; continue
        s = tier1(pos, staff)
        if s:
            write_match(cur, pos, s["staff_id"], "email", 1.0); counts["email"] += 1; continue
        hits = tier2(pos, staff)
        if len(hits) == 1:
            s, method = hits[0]
            write_match(cur, pos, s["staff_id"], method, 0.95); counts[method] += 1; continue
        pending.append(pos)
    conn.commit()
    for pos in pending:
        cur.execute("""SELECT DISTINCT a.program_id FROM pub.author_match m
                       JOIN org.staff_assignment a ON a.staff_id = m.staff_id
                       WHERE m.wos_uid = %s AND make_date(%s, 7, 1) BETWEEN a.from_date AND coalesce(a.to_date, DATE '9999-12-31')""",
                    (pos["wos_uid"], pos["year"]))
        matched_programs = {r[0] for r in cur.fetchall()}
        cands = tier3(cur, pos, staff, matched_programs)
        if not cands:
            queue(cur, pos, [], "no_candidate"); counts["queued"] += 1
        elif cands[0]["score"] >= T3_ACCEPT and (len(cands) == 1 or cands[0]["score"] - cands[1]["score"] >= T3_MARGIN):
            write_match(cur, pos, cands[0]["staff_id"], "fuzzy", cands[0]["score"], cands[0]["why"]); counts["fuzzy"] += 1
        else:
            queue(cur, pos, cands, "ambiguous" if len(cands) > 1 else "low_score"); counts["queued"] += 1
    conn.commit()
    print(f"{len(positions)} unmatched IITA author positions considered")
    for k, v in counts.items():
        print(f"  {k:<14} {v}")


def apply_decisions(conn, path):
    """decisions.csv: wos_uid, seq, decision (staff_id | not_staff), decided_by, note"""
    cur = conn.cursor()
    n = 0
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            uid, seq, dec = row["wos_uid"], int(row["seq"]), row["decision"].strip()
            who, note = row.get("decided_by") or "reviewer", row.get("note") or None
            if dec == "not_staff":
                cur.execute("UPDATE pub.review_queue SET status = 'not_staff' WHERE wos_uid = %s AND seq = %s", (uid, seq))
            else:
                pos = {"wos_uid": uid, "seq": seq}
                write_match(cur, pos, dec, "manual", 1.0, note, who)
                # learn the spelling if it differs from the registry
                cur.execute("""INSERT INTO org.staff_alias (staff_id, alias_surname_n, alias_initials, source, confirmed_by)
                               SELECT %s, pa.surname_n, pa.initials, 'manual', %s
                               FROM pub.paper_author pa JOIN org.staff s ON s.staff_id = %s
                               WHERE pa.wos_uid = %s AND pa.seq = %s AND pa.surname_n <> s.surname_n
                               ON CONFLICT DO NOTHING""", (dec, who, dec, uid, seq))
            n += 1
    conn.commit()
    print(f"applied {n} decisions from {path}")


def report(conn):
    cur = conn.cursor()
    cur.execute("""
        WITH truth AS (SELECT wos_uid, seq, staff_id, defect FROM pub.answer_key),
        pred AS (SELECT wos_uid, seq, staff_id, method FROM pub.author_match)
        SELECT coalesce(p.method, '(unmatched)') AS method,
               count(*) FILTER (WHERE p.staff_id IS NOT NULL AND p.staff_id = t.staff_id) AS correct,
               count(*) FILTER (WHERE p.staff_id IS NOT NULL AND p.staff_id IS DISTINCT FROM t.staff_id) AS wrong,
               count(*) FILTER (WHERE p.staff_id IS NULL AND t.staff_id IS NOT NULL) AS missed,
               count(*) FILTER (WHERE p.staff_id IS NULL AND t.staff_id IS NULL) AS correctly_unmatched
        FROM truth t
        JOIN pub.paper_author pa USING (wos_uid, seq)
        LEFT JOIN pred p USING (wos_uid, seq)
        WHERE pa.is_iita
        GROUP BY 1 ORDER BY 1""")
    rows = cur.fetchall()
    print(f"{'method':<16}{'correct':>9}{'wrong':>7}{'missed':>8}{'not-staff ok':>14}")
    tot_c = tot_w = tot_m = 0
    for m, c, w, mi, cu in rows:
        print(f"{m:<16}{c:>9}{w:>7}{mi:>8}{cu:>14}")
        tot_c += c; tot_w += w; tot_m += mi
    prec = tot_c / (tot_c + tot_w) if tot_c + tot_w else 0
    rec = tot_c / (tot_c + tot_m) if tot_c + tot_m else 0
    print(f"\nprecision {prec:.4f}   recall {rec:.4f}   (over IITA-affiliated author positions of staff)")
    cur.execute("""SELECT t.defect, count(*) AS n,
                          count(*) FILTER (WHERE p.staff_id = t.staff_id) AS matched_right,
                          count(*) FILTER (WHERE p.staff_id IS NOT NULL AND p.staff_id <> t.staff_id) AS matched_wrong
                   FROM pub.answer_key t JOIN pub.paper_author pa USING (wos_uid, seq)
                   LEFT JOIN pub.author_match p USING (wos_uid, seq)
                   WHERE pa.is_iita AND t.staff_id IS NOT NULL GROUP BY 1 ORDER BY 2 DESC""")
    print(f"\n{'defect':<22}{'n':>5}{'right':>7}{'wrong':>7}")
    for dfc, n, r, w in cur.fetchall():
        print(f"{dfc:<22}{n:>5}{r:>7}{w:>7}")
    cur.execute("SELECT status, reason, count(*) FROM pub.review_queue GROUP BY 1, 2 ORDER BY 1, 2")
    print("\nreview queue:", ", ".join(f"{s}/{r}={n}" for s, r, n in cur.fetchall()) or "empty")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", metavar="decisions.csv")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    with db.connect() as conn:
        if a.apply:
            apply_decisions(conn, a.apply)
        elif a.report:
            report(conn)
        else:
            run(conn)


if __name__ == "__main__":
    main()

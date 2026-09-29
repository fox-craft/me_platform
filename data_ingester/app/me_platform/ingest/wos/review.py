#!/usr/bin/env python3
"""Stand-in for the human reviewer (tier 4). Reads the open review queue and
writes data/decisions.csv with the decision a reviewer would reach by looking
at the paper — which, in this PoC, the answer key already knows. In production
the file is produced by people (or, later, a small review page); its format is
what match_authors.py --apply consumes:

    wos_uid, seq, decision (staff_id | not_staff), decided_by, note
"""
import csv
import os

import psycopg

from me_platform import db  # seam: connection settings live in one place
DSN = db.dsn()
HERE = os.path.dirname(os.path.abspath(__file__))
with db.connect() as conn:
    rows = conn.execute("""
        SELECT q.wos_uid, q.seq, q.raw_name, q.reason, q.candidates, k.staff_id
        FROM pub.review_queue q LEFT JOIN pub.answer_key k USING (wos_uid, seq)
        WHERE q.status = 'open' ORDER BY q.wos_uid, q.seq""").fetchall()
out = os.path.join(os.environ.get("ME_SEED_DIR", os.path.join(HERE, "..", "..", "..", "seed")), "publications", "decisions.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["wos_uid", "seq", "decision", "decided_by", "note"])
    for uid, seq, name, reason, cands, truth in rows:
        if truth:
            note = f"{name}: confirmed from the paper's author list and address ({reason}; candidates {', '.join(c['staff_id'] for c in cands)})"
            w.writerow([uid, seq, truth, "science.office", note])
        else:
            w.writerow([uid, seq, "not_staff", "science.office", f"{name}: visiting PhD student, not on the staff register"])
print(f"{len(rows)} decisions written to {out}")

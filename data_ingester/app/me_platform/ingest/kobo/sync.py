#!/usr/bin/env python3
"""
me_platform.ingest.kobo.sync (was ssv-warehouse/kobo_sync.py) — incremental extraction from the KoboToolbox REST API (v2)
into the kobo.submission landing table.

Behavior:
  * For each registered asset (kobo.asset), pulls submissions with
    _id > last synced _id, in ascending _id order, page by page.
  * Upserts into kobo.submission on (asset_uid, sub_id) — raw jsonb only;
    generated columns and views derive everything else.
  * --full re-pulls everything for the asset and upserts, which also captures
    submissions edited after initial sync (enable if you use Kobo's edit links).
  * --reconcile pulls nothing: it compares the source's submission count
    (Kobo's ?limit=1 "count") with the warehouse count per asset, logs the
    result to kobo.reconcile_log, and exits non-zero on any mismatch so a
    scheduler can alert. Add --fix to run a --full pass for mismatched assets
    and re-check. Because the upsert is idempotent, equal counts mean no
    omissions and no duplicates; warehouse > source means records were deleted
    at the source (kept here by design).

Suggested production schedule:
  weekly   kobo_sync.py && kobo_sync.py --reconcile
  monthly  kobo_sync.py --full            (captures edits; always safe to run)

Configuration (environment):
  KOBO_URL    base URL, default https://kf.kobotoolbox.org
  KOBO_TOKEN  API token (Account settings -> Security -> API key)
  PG_DSN      e.g. postgresql://user:pass@host:5432/iita_me (via me_platform.db)

Register a form once before syncing:
  INSERT INTO kobo.asset (asset_uid, survey_code, title, vocab_version)
  VALUES ('aXXXXXXXXXXXXXXXXXXXXXX', 'EF2', 'Endline Farmer Survey II', '1.1');

Then run (e.g. from cron):
  python3 kobo_sync.py                # incremental, all registered assets
  python3 kobo_sync.py --asset aXXXX  # one asset
  python3 kobo_sync.py --full         # full re-pull (captures edits)
  python3 kobo_sync.py --reconcile    # source vs warehouse counts; exit 2 on mismatch
  python3 kobo_sync.py --reconcile --fix   # ...and --full any mismatched asset

Dependencies: requests, psycopg (pip install requests "psycopg[binary]")
"""
import argparse
import json
import os
import sys

import psycopg
import requests

from me_platform import db
from me_platform.ingest.kobo.repeats import unpack_repeats

KOBO_URL = os.environ.get("KOBO_URL", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")
PAGE_SIZE = int(os.environ.get("KOBO_PAGE_SIZE", "1000"))

# Seam (me_platform): rows are stamped with a stg.load_batch and their arrival
# path; repeat groups are unpacked into kobo.repeat after each upsert.
UPSERT = """
INSERT INTO kobo.submission (asset_uid, sub_id, data, batch_id, arrival_path, fetched_at)
VALUES (%(asset_uid)s, %(sub_id)s, %(data)s, %(batch_id)s, %(arrival_path)s,
        coalesce(%(fetched_at)s, now()))
ON CONFLICT (asset_uid, sub_id)
DO UPDATE SET data = EXCLUDED.data, fetched_at = EXCLUDED.fetched_at,
              batch_id = EXCLUDED.batch_id, arrival_path = EXCLUDED.arrival_path
"""


class AssetNotOnServer(Exception):
    """The asset UID is registered in kobo.asset but absent from KOBO_URL.

    Expected in the PoC: the synthetic demo assets (aSYN*) are local fixtures —
    the views JOIN kobo.asset, so they must be registered — while only the
    genuinely deployed forms exist on KoboToolbox. Skipped rather than fatal, so
    one live asset can be synced alongside them.
    """


def _get(session: requests.Session, url: str, params: dict, timeout: int):
    try:
        resp = session.get(url, params=params, timeout=timeout)
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            raise AssetNotOnServer(url) from None
        raise
    return resp


def fetch_pages(session: requests.Session, asset_uid: str, since_id: int):
    """Yield submission dicts with _id > since_id, ascending."""
    url = f"{KOBO_URL}/api/v2/assets/{asset_uid}/data.json"
    params = {
        "query": json.dumps({"_id": {"$gt": since_id}}),
        "sort": json.dumps({"_id": 1}),
        "limit": PAGE_SIZE,
        "start": 0,
    }
    while True:
        resp = _get(session, url, params, timeout=120)
        payload = resp.json()
        results = payload.get("results", [])
        if not results:
            return
        yield from results
        if len(results) < PAGE_SIZE:
            return
        # advance by id (robust against concurrent inserts, unlike offset paging)
        params["query"] = json.dumps({"_id": {"$gt": results[-1]["_id"]}})
        params["start"] = 0


def sync_asset(conn: psycopg.Connection, session: requests.Session,
               asset_uid: str, full: bool) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT coalesce((SELECT last_sub_id FROM kobo.sync_state "
            "WHERE asset_uid = %s), 0)", (asset_uid,))
        since_id = 0 if full else cur.fetchone()[0]
        arrival = "backfill" if (full or since_id == 0) else "pull"
        batch_id = db.begin_batch(cur, "kobo", arrival, {"asset_uid": asset_uid, "since_id": since_id})

    n, max_id = 0, 0
    batch, subs = [], []

    def flush(cur) -> int:
        """Write the parent submissions, THEN their repeat groups.

        kobo.repeat has an FK to kobo.submission (asset_uid, sub_id), so the
        parents have to exist before unpack_repeats runs — unpacking inside the
        fetch loop violates it on the first submission carrying a repeat group.
        """
        if not batch:
            return 0
        cur.executemany(UPSERT, batch)
        for sub in subs:
            unpack_repeats(cur, asset_uid, sub["_id"], sub)
        written = len(batch)
        batch.clear()
        subs.clear()
        return written

    with conn.cursor() as cur:
        for sub in fetch_pages(session, asset_uid, since_id):
            batch.append({
                "asset_uid": asset_uid,
                "sub_id": sub["_id"],
                "data": json.dumps(sub),
                "batch_id": batch_id,
                "arrival_path": arrival,
                "fetched_at": None,          # pull: coalesce() stamps now()
            })
            subs.append(sub)
            max_id = max(max_id, sub["_id"])
            if len(batch) >= 500:
                n += flush(cur)
        n += flush(cur)

        if max_id or not full:
            cur.execute(
                """
                INSERT INTO kobo.sync_state (asset_uid, last_sub_id, last_run_at, last_run_n)
                VALUES (%s, %s, now(), %s)
                ON CONFLICT (asset_uid) DO UPDATE SET
                  last_sub_id = GREATEST(kobo.sync_state.last_sub_id, EXCLUDED.last_sub_id),
                  last_run_at = now(),
                  last_run_n  = EXCLUDED.last_run_n
                """,
                (asset_uid, max_id or since_id, n))
        db.finish_batch(cur, batch_id, n)
    conn.commit()
    return n


def promote_inbox(conn: psycopg.Connection) -> int:
    """Move pushed submissions (kobo.inbox, written by ingest.kobo.push) into
    kobo.submission under a 'push' batch. Idempotent; rows keep promoted_at.

    fetched_at carries kobo.inbox.received_at rather than now(). On the push
    path the row reached us when the receiver wrote the inbox row; promotion is
    a separate, operator-scheduled step, so stamping now() would make
    fetched_at - submitted_at measure when someone ran make kobo-promote
    instead of arrival latency — the "near real time" acceptance number
    (docs/poc-integration-and-acceptance-plan.md, reported by make status).
    On the pull path the two coincide, and fetched_at stays now().
    """
    with conn.cursor() as cur:
        cur.execute("SELECT inbox_id, asset_uid, sub_id, data, received_at FROM kobo.inbox "
                    "WHERE promoted_at IS NULL ORDER BY inbox_id")
        rows = cur.fetchall()
        if not rows:
            return 0
        batch_id = db.begin_batch(cur, "kobo", "push")
        n = 0
        for inbox_id, asset_uid, sub_id, data, received_at in rows:
            sub = data if isinstance(data, dict) else json.loads(data)
            sid = sub_id or sub.get("_id")
            if sid is None:
                cur.execute("UPDATE kobo.inbox SET error = 'no _id in payload' WHERE inbox_id = %s", (inbox_id,))
                continue
            cur.execute(UPSERT, {"asset_uid": asset_uid, "sub_id": sid, "data": json.dumps(sub),
                                 "batch_id": batch_id, "arrival_path": "push",
                                 "fetched_at": received_at})
            unpack_repeats(cur, asset_uid, sid, sub)
            cur.execute("UPDATE kobo.inbox SET promoted_at = now() WHERE inbox_id = %s", (inbox_id,))
            n += 1
        db.finish_batch(cur, batch_id, n)
    conn.commit()
    return n


def source_count(session: requests.Session, asset_uid: str) -> int:
    """Number of submissions Kobo holds for the asset, without transferring them."""
    url = f"{KOBO_URL}/api/v2/assets/{asset_uid}/data.json"
    resp = _get(session, url, {"limit": 1}, timeout=60)
    return int(resp.json()["count"])


def reconcile_asset(conn: psycopg.Connection, session: requests.Session,
                    asset_uid: str) -> tuple[int, int]:
    """Compare source vs warehouse counts, log the result, return (source, warehouse)."""
    src = source_count(session, asset_uid)
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM kobo.submission WHERE asset_uid = %s",
                    (asset_uid,))
        wh = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO kobo.reconcile_log (asset_uid, source_count, warehouse_count) "
            "VALUES (%s, %s, %s)", (asset_uid, src, wh))
    conn.commit()
    return src, wh


def describe(src: int, wh: int) -> str:
    if src == wh:
        return "OK"
    if src > wh:
        return f"MISMATCH: {src - wh} missing in warehouse"
    return f"MISMATCH: {wh - src} more in warehouse than at source (deleted at source?)"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--asset", help="sync only this asset UID")
    ap.add_argument("--full", action="store_true",
                    help="re-pull all submissions (captures edited records)")
    ap.add_argument("--reconcile", action="store_true",
                    help="compare source vs warehouse counts instead of syncing; "
                         "exit status 2 on any mismatch")
    ap.add_argument("--fix", action="store_true",
                    help="with --reconcile: run a --full pass for mismatched assets, "
                         "then re-check")
    ap.add_argument("--promote-inbox", action="store_true",
                    help="only promote pushed submissions from kobo.inbox (no API calls)")
    args = ap.parse_args()
    if args.fix and not args.reconcile:
        ap.error("--fix only makes sense with --reconcile")

    if args.promote_inbox:
        with db.connect() as conn:
            print(f"promoted {promote_inbox(conn)} pushed submission(s)")
        return

    if not KOBO_TOKEN:
        sys.exit("KOBO_TOKEN is not set")

    session = requests.Session()
    session.headers["Authorization"] = f"Token {KOBO_TOKEN}"

    with db.connect() as conn:
        promote_inbox(conn)
        with conn.cursor() as cur:
            if args.asset:
                cur.execute("SELECT asset_uid FROM kobo.asset WHERE asset_uid = %s",
                            (args.asset,))
            else:
                cur.execute("SELECT asset_uid FROM kobo.asset ORDER BY asset_uid")
            assets = [r[0] for r in cur.fetchall()]
        if not assets:
            sys.exit("No assets registered in kobo.asset — insert one first (see docstring).")

        if args.reconcile:
            mismatched, absent = [], []
            for uid in assets:
                try:
                    src, wh = reconcile_asset(conn, session, uid)
                except AssetNotOnServer:
                    absent.append(uid)
                    continue
                print(f"{uid}: source={src} warehouse={wh} {describe(src, wh)}")
                if src != wh:
                    mismatched.append(uid)
            if absent:
                print(f"{len(absent)} asset(s) not on {KOBO_URL}, not reconcilable "
                      f"(local fixtures): {', '.join(absent)}")
            if mismatched and args.fix:
                still = []
                for uid in mismatched:
                    n = sync_asset(conn, session, uid, full=True)
                    src, wh = reconcile_asset(conn, session, uid)
                    print(f"{uid}: --full upserted {n}; re-check source={src} "
                          f"warehouse={wh} {describe(src, wh)}")
                    if src != wh:
                        still.append(uid)
                mismatched = still
            if mismatched:
                print(f"RECONCILE FAILED for {len(mismatched)} asset(s): "
                      f"{', '.join(mismatched)}", file=sys.stderr)
                sys.exit(2)
            print("RECONCILE OK: all assets present on the server match")
            return

        skipped = []
        for uid in assets:
            try:
                n = sync_asset(conn, session, uid, args.full)
            except AssetNotOnServer:
                skipped.append(uid)
                print(f"{uid}: skipped — not on {KOBO_URL}")
                continue
            print(f"{uid}: upserted {n} submission(s)")
        if skipped:
            print(f"{len(skipped)} asset(s) not on {KOBO_URL} (local fixtures)")


if __name__ == "__main__":
    main()

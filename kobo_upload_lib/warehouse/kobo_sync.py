#!/usr/bin/env python3
"""
kobo_sync.py — incremental extraction from the KoboToolbox REST API (v2)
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
  PG_DSN      e.g. postgresql://user:pass@host:5432/warehouse

Register a form once before syncing:
  INSERT INTO kobo.asset (asset_uid, survey_code, title, vocab_version)
  VALUES ('aXXXXXXXXXXXXXXXXXXXXXX', 'EF2', 'Endline Farmer Survey II', '1.2');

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

KOBO_URL = os.environ.get("KOBO_URL", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")
PG_DSN = os.environ.get("PG_DSN")
PAGE_SIZE = int(os.environ.get("KOBO_PAGE_SIZE", "1000"))

UPSERT = """
INSERT INTO kobo.submission (asset_uid, sub_id, data)
VALUES (%(asset_uid)s, %(sub_id)s, %(data)s)
ON CONFLICT (asset_uid, sub_id)
DO UPDATE SET data = EXCLUDED.data, fetched_at = now()
"""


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
        resp = session.get(url, params=params, timeout=120)
        resp.raise_for_status()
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

    n, max_id = 0, 0
    batch = []
    with conn.cursor() as cur:
        for sub in fetch_pages(session, asset_uid, since_id):
            batch.append({
                "asset_uid": asset_uid,
                "sub_id": sub["_id"],
                "data": json.dumps(sub),
            })
            max_id = max(max_id, sub["_id"])
            if len(batch) >= 500:
                cur.executemany(UPSERT, batch)
                n += len(batch)
                batch.clear()
        if batch:
            cur.executemany(UPSERT, batch)
            n += len(batch)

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
    conn.commit()
    return n


def source_count(session: requests.Session, asset_uid: str) -> int:
    """Number of submissions Kobo holds for the asset, without transferring them."""
    url = f"{KOBO_URL}/api/v2/assets/{asset_uid}/data.json"
    resp = session.get(url, params={"limit": 1}, timeout=60)
    resp.raise_for_status()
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
    args = ap.parse_args()
    if args.fix and not args.reconcile:
        ap.error("--fix only makes sense with --reconcile")

    if not KOBO_TOKEN:
        sys.exit("KOBO_TOKEN is not set")
    if not PG_DSN:
        sys.exit("PG_DSN is not set")

    session = requests.Session()
    session.headers["Authorization"] = f"Token {KOBO_TOKEN}"

    with psycopg.connect(PG_DSN) as conn:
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
            mismatched = []
            for uid in assets:
                src, wh = reconcile_asset(conn, session, uid)
                print(f"{uid}: source={src} warehouse={wh} {describe(src, wh)}")
                if src != wh:
                    mismatched.append(uid)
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
            print("RECONCILE OK: all assets match")
            return

        for uid in assets:
            n = sync_asset(conn, session, uid, args.full)
            print(f"{uid}: upserted {n} submission(s)")


if __name__ == "__main__":
    main()

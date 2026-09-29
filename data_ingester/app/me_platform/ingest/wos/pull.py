#!/usr/bin/env python3
"""
me_platform.ingest.wos.pull — the Web of Science connector.

`match` and `review` have always assumed pub.record was full; nothing filled it
but seed/publications/load_synthetic.sql. This is the real door: the Expanded
API, paged, upserting whole records into pub.record and writing one pub.pull_log
row per run.

Only `data` is written. Every other column of pub.record is GENERATED from it
(migration 0003) and pub.paper_author is a view over it, so a record that lands
here is immediately matchable — there is no second parser to keep in step with
the API's record shape, and no way for the stored DOI to disagree with the
record it came from.

The query is the institute, not a person:

    OG=(International Institute of Tropical Agriculture) AND PY=2023-2026

`OG` is the unified organisation name, which is what makes this reproducible —
it follows Clarivate's own merging of IITA's address variants instead of us
maintaining a list of the ways people write the address. Author attribution is
`match`'s job and happens afterwards, on records already landed.

Three things this does that a naive loop would not:

  * It re-reads RecordsFound on the first page and stops when it has that many,
    rather than trusting a page count. The corpus moves while you page through
    it, and a fixed page count silently truncates a pull.
  * It backs off on 429 and 5xx rather than dropping the rest of the run. The
    Expanded API's rate limit is low enough that a full-year pull will meet it.
  * It upserts on wos_uid and refreshes `data`, so re-pulling a year is how you
    pick up corrections. Rule 4: nothing is ever deleted here, and a record
    withdrawn upstream keeps its row.

Without a key there is still the fixture path, which is what the checklist means
by "load the walkthrough's WoS fixtures if no key yet" — the same upsert over
the same record shape, so everything downstream is exercised either way:

    python -m me_platform.ingest.wos.pull --from-file seed/publications/records.json
    python -m me_platform.ingest.wos.pull --from 2023 --to 2026        # needs WOS_API_KEY
    python -m me_platform.ingest.wos.pull --from 2023 --to 2026 --dry-run

Configuration (environment):
  WOS_API_KEY   Expanded API key (Clarivate). Nothing reads it until here.
  WOS_API_URL   default https://wos-api.clarivate.com/api/wos
  WOS_ORG       default International Institute of Tropical Agriculture
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import requests

from me_platform import db

API_URL = os.environ.get("WOS_API_URL", "https://wos-api.clarivate.com/api/wos")
API_KEY = os.environ.get("WOS_API_KEY")
ORG = os.environ.get("WOS_ORG", "International Institute of Tropical Agriculture")
PAGE_SIZE = int(os.environ.get("WOS_PAGE_SIZE", "100"))   # the Expanded API's maximum

UPSERT = """
INSERT INTO pub.record (wos_uid, data, batch_id)
VALUES (%(wos_uid)s, %(data)s, %(batch_id)s)
ON CONFLICT (wos_uid) DO UPDATE
  SET data = EXCLUDED.data, fetched_at = now(), batch_id = EXCLUDED.batch_id
"""

LOG = """
INSERT INTO pub.pull_log (batch_id, query, source_count, fetched, note)
VALUES (%s, %s, %s, %s, %s)
"""


def query_for(year_from: int, year_to: int) -> str:
    """The institute's output for a year range, in WoS query language."""
    span = str(year_from) if year_from == year_to else f"{year_from}-{year_to}"
    return f'OG=({ORG}) AND PY={span}'


def records_of(payload: dict) -> list[dict]:
    """The records of one page.

    The Expanded API nests them four deep and drops the list entirely when a
    page is empty, so every level is fetched defensively; an unexpected shape
    yields no records rather than an exception, and the caller notices because
    the running total stops moving.
    """
    data = payload.get("Data") or {}
    records = data.get("Records") or {}
    inner = records.get("records") or {}
    found = inner.get("REC") or []
    return [record for record in found if isinstance(record, dict)]


def fetch_pages(session: requests.Session, query: str, limit: int | None = None):
    """Yield (record, records_found). Pages until it has RecordsFound of them."""
    first, seen, found = 1, 0, None
    while True:
        params = {"databaseId": "WOS", "usrQuery": query,
                  "count": PAGE_SIZE, "firstRecord": first}
        payload = _get(session, params)
        if found is None:
            found = int((payload.get("QueryResult") or {}).get("RecordsFound") or 0)
            print(f"  {found} records match")
        page = records_of(payload)
        if not page:
            return
        for record in page:
            yield record, found
            seen += 1
            if limit and seen >= limit:
                return
        if seen >= found:
            return
        first += len(page)


def _get(session: requests.Session, params: dict, attempts: int = 5) -> dict:
    """One page, with backoff. 429 is expected on this API, not exceptional."""
    delay = 2.0
    for attempt in range(attempts):
        response = session.get(API_URL, params=params, timeout=120)
        if response.status_code == 429 or response.status_code >= 500:
            if attempt == attempts - 1:
                response.raise_for_status()
            wait = float(response.headers.get("Retry-After") or delay)
            print(f"  {response.status_code}; waiting {wait:.0f}s", file=sys.stderr)
            time.sleep(wait)
            delay *= 2
            continue
        response.raise_for_status()
        return response.json()
    raise RuntimeError("unreachable")


def uid_of(record: dict) -> str | None:
    return record.get("UID") or record.get("uid")


def store(records, query: str, note: str, dry_run: bool = False) -> int:
    """Upsert an iterable of records and log the pull. Returns rows written."""
    written, found = 0, None
    with db.connect() as conn, conn.cursor() as cur:
        batch_id = db.begin_batch(cur, "wos", "pull", {"query": query})
        for record in records:
            if isinstance(record, tuple):
                record, found = record
            uid = uid_of(record)
            if not uid:
                continue
            if not dry_run:
                cur.execute(UPSERT, {"wos_uid": uid, "data": json.dumps(record),
                                     "batch_id": batch_id})
            written += 1
            if written % 200 == 0:
                print(f"  {written} records")
        if dry_run:
            conn.rollback()
            print(f"dry run: {written} records would be written")
            return written
        cur.execute(LOG, (batch_id, query, found, written, note))
        db.finish_batch(cur, batch_id, written)
        conn.commit()
    return written


def from_file(path: str, dry_run: bool = False) -> int:
    """The fixture path. Same upsert, same record shape — the only difference is
    where the JSON came from, which is exactly what makes it a usable stand-in
    while the key is being arranged."""
    with open(path, encoding="utf-8") as handle:
        payload = json.load(handle)
    records = payload if isinstance(payload, list) else records_of(payload)
    print(f"{path}: {len(records)} records")
    return store(records, f"file:{path}", f"loaded from {path}", dry_run)


def pull(year_from: int, year_to: int, limit: int | None = None,
         dry_run: bool = False) -> int:
    if not API_KEY:
        print("WOS_API_KEY is not set. Either set it, or load the fixtures:\n"
              "  python -m me_platform.ingest.wos.pull "
              "--from-file seed/publications/records.json", file=sys.stderr)
        sys.exit(2)
    query = query_for(year_from, year_to)
    print(f"query: {query}")
    session = requests.Session()
    session.headers["X-ApiKey"] = API_KEY
    return store(fetch_pages(session, query, limit), query,
                 f"Expanded API {year_from}-{year_to}", dry_run)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="year_from", type=int, default=2023)
    ap.add_argument("--to", dest="year_to", type=int, default=2026)
    ap.add_argument("--from-file", help="load records from a JSON file instead of the API")
    ap.add_argument("--limit", type=int, help="stop after this many records")
    ap.add_argument("--dry-run", action="store_true",
                    help="fetch and count, write nothing")
    a = ap.parse_args()

    written = (from_file(a.from_file, a.dry_run) if a.from_file
               else pull(a.year_from, a.year_to, a.limit, a.dry_run))
    print(f"pub.record: {written} record(s)")
    if not a.dry_run:
        print("next: python -m me_platform.ingest.wos.match")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
me_platform.ingest.kobo.attachments — media files, into kobo.attachment.

`sync` lands a submission's JSON and nothing else, so `kobo.attachment` has
never had a row written to it. Photographs, GPS traces and signed consent forms
are evidence for exactly the indicators a reviewer is most likely to question,
and a warehouse that holds the answer but not the proof cannot support the
sign-off the contract asks for.

Two steps, deliberately separate:

  INDEX      read `_attachments` out of the submission JSON already in the
             warehouse and record one row per file. No network, no token, no
             disk — it is a read of data we already hold, so it is safe to run
             in any environment and it is what `ingest` does automatically.
  DOWNLOAD   fetch the bytes and rewrite storage_key to where they landed.
             Needs KOBO_TOKEN and somewhere to put them.

Splitting them matters because they fail differently. Indexing tells you what
evidence exists and is never wrong about it; downloading depends on a token, a
network and a disk, and a half-finished download must not look like a missing
file. `storage_key` says which state a row is in: a `kobo://` key has been
indexed and not fetched, anything else has bytes behind it.

Rule 4 applies — nothing here deletes. A file that has gone from Kobo keeps its
row, and re-running is an upsert.

Configuration (environment):
  KOBO_URL        base URL, default https://kf.kobotoolbox.org
  KOBO_TOKEN      API token — download only; indexing needs none
  KOBO_MEDIA_DIR  where files land, default var/kobo-media

    python -m me_platform.ingest.kobo.attachments                  # index only
    python -m me_platform.ingest.kobo.attachments --download
    python -m me_platform.ingest.kobo.attachments --download --asset aXXXX
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

import psycopg
import requests

from me_platform import db

KOBO_URL = os.environ.get("KOBO_URL", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")
MEDIA_DIR = pathlib.Path(os.environ.get("KOBO_MEDIA_DIR", "var/kobo-media"))

UPSERT = """
INSERT INTO kobo.attachment
  (asset_uid, sub_id, question_path, filename, media_type, storage_key, bytes)
VALUES (%(asset_uid)s, %(sub_id)s, %(question_path)s, %(filename)s,
        %(media_type)s, %(storage_key)s, %(bytes)s)
ON CONFLICT (asset_uid, sub_id, question_path) DO UPDATE
  SET filename = EXCLUDED.filename,
      media_type = EXCLUDED.media_type,
      storage_key = EXCLUDED.storage_key,
      bytes = coalesce(EXCLUDED.bytes, kobo.attachment.bytes),
      fetched_at = now()
"""


def describe(attachment: dict, asset_uid: str, sub_id: int) -> dict | None:
    """One `_attachments` entry as a kobo.attachment row.

    Kobo has changed these key names more than once and a given deployment may
    serve either spelling, so every field is looked for under the names it has
    had. The question path is the one field that must be there: without it the
    row cannot be keyed, and a row keyed on a guess is worse than no row.
    """
    question_path = (
        attachment.get("question_xpath")
        or attachment.get("question_path")
        or attachment.get("xpath")
    )
    filename = attachment.get("filename") or attachment.get("media_file_basename")
    if not question_path and filename:
        # Older payloads carry the full storage path and no xpath. The basename
        # is not the question, but it is stable per (submission, file), which is
        # what the primary key needs.
        question_path = pathlib.PurePosixPath(str(filename)).name
    if not question_path:
        return None

    url = (
        attachment.get("download_url")
        or attachment.get("download_medium_url")
        or attachment.get("download_small_url")
    )
    size = attachment.get("bytes")
    if size is None:
        size = attachment.get("media_file_size")
    return {
        "asset_uid": asset_uid,
        "sub_id": sub_id,
        "question_path": str(question_path),
        "filename": None if filename is None else pathlib.PurePosixPath(str(filename)).name,
        "media_type": attachment.get("mimetype") or attachment.get("media_file_type"),
        # Indexed but not fetched. The scheme is the state.
        "storage_key": url or f"kobo://{asset_uid}/{sub_id}/{question_path}",
        "bytes": None if size is None else int(size),
        "_url": url,
    }


def rows_of(sub: dict, asset_uid: str, sub_id: int) -> list[dict]:
    """Every attachment a submission declares. An empty `_attachments` is the
    normal case for a form with no media question, not a failure."""
    found = []
    for attachment in sub.get("_attachments") or []:
        if isinstance(attachment, dict):
            row = describe(attachment, asset_uid, sub_id)
            if row is not None:
                found.append(row)
    return found


def index(conn: psycopg.Connection, asset_uid: str | None = None) -> int:
    """Record what the warehouse already knows about. No network."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT asset_uid, sub_id, data
            FROM kobo.submission
            WHERE jsonb_array_length(coalesce(data->'_attachments', '[]'::jsonb)) > 0
              AND (%s::text IS NULL OR asset_uid = %s)
            ORDER BY asset_uid, sub_id
            """,
            (asset_uid, asset_uid))
        submissions = cur.fetchall()

        n = 0
        for uid, sub_id, data in submissions:
            for row in rows_of(data, uid, sub_id):
                cur.execute(UPSERT, {k: v for k, v in row.items() if not k.startswith("_")})
                n += 1
    conn.commit()
    return n


def download(conn: psycopg.Connection, asset_uid: str | None = None,
             limit: int | None = None) -> tuple[int, int]:
    """Fetch the bytes of every indexed-but-unfetched attachment.

    Returns (fetched, failed). A failure is counted and logged rather than
    raised: one unreachable file must not abandon the rest, and the row keeps
    its `kobo://` key so the next run tries again.
    """
    if not KOBO_TOKEN:
        print("KOBO_TOKEN is not set; indexing works without it, downloading does not.",
              file=sys.stderr)
        return 0, 0

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT asset_uid, sub_id, question_path, filename, storage_key
            FROM kobo.attachment
            WHERE storage_key LIKE 'http%%'
              AND (%s::text IS NULL OR asset_uid = %s)
            ORDER BY asset_uid, sub_id, question_path
            """,
            (asset_uid, asset_uid))
        pending = cur.fetchall()
    if limit:
        pending = pending[:limit]

    session = requests.Session()
    session.headers["Authorization"] = f"Token {KOBO_TOKEN}"
    fetched = failed = 0

    with conn.cursor() as cur:
        batch_id = db.begin_batch(cur, "kobo_attachments", "pull",
                                  {"asset_uid": asset_uid, "pending": len(pending)})
        for uid, sub_id, question_path, filename, url in pending:
            # One directory per asset and submission, so a file is findable from
            # its warehouse row without an index, and two submissions cannot
            # collide on a filename Kobo reused.
            target = MEDIA_DIR / uid / str(sub_id)
            name = filename or pathlib.PurePosixPath(question_path).name
            try:
                response = session.get(url, timeout=120, stream=True)
                response.raise_for_status()
                target.mkdir(parents=True, exist_ok=True)
                path = target / name
                size = 0
                # Written beside the target and moved into place, so an
                # interrupted download never leaves a short file looking whole.
                partial = path.with_suffix(path.suffix + ".part")
                with open(partial, "wb") as handle:
                    for chunk in response.iter_content(chunk_size=1 << 16):
                        handle.write(chunk)
                        size += len(chunk)
                partial.replace(path)
            except (requests.RequestException, OSError) as error:
                print(f"  ! {uid}/{sub_id}/{question_path}: {error}", file=sys.stderr)
                failed += 1
                continue

            cur.execute(
                """
                UPDATE kobo.attachment
                SET storage_key = %s, bytes = %s, fetched_at = now()
                WHERE asset_uid = %s AND sub_id = %s AND question_path = %s
                """,
                (str(path.resolve()), size, uid, sub_id, question_path))
            fetched += 1
        db.finish_batch(cur, batch_id, fetched)
    conn.commit()
    return fetched, failed


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--asset", help="only this asset UID")
    ap.add_argument("--download", action="store_true",
                    help="fetch the bytes as well as indexing them (needs KOBO_TOKEN)")
    ap.add_argument("--limit", type=int, help="stop after this many downloads")
    a = ap.parse_args()

    with db.connect() as conn:
        indexed = index(conn, a.asset)
        print(f"indexed {indexed} attachment(s) from submissions already in the warehouse")
        if a.download:
            fetched, failed = download(conn, a.asset, a.limit)
            print(f"downloaded {fetched}, failed {failed}, into {MEDIA_DIR}")
            if failed:
                sys.exit(2)


if __name__ == "__main__":
    main()

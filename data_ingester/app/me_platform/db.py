"""
me_platform.db — the one place connection settings and load batches live.

Every moved script used to read PG_DSN itself; they now call connect(), and
every connector stamps its rows with a batch from begin_batch()/finish_batch()
so the staging monitor (stg.v_batch_status) and the deliverable-4 tests read
one table whatever the source.

Environment:
  PG_DSN   postgresql://user:pass@host:5432/iita_me   (required)
"""
from __future__ import annotations

import json
import os
import sys
from contextlib import contextmanager
from typing import Iterator

import psycopg

DEFAULT_DSN = "postgresql://localhost/iita_me"


def dsn() -> str:
    return os.environ.get("PG_DSN") or DEFAULT_DSN


def connect(**kw) -> psycopg.Connection:
    """A psycopg connection to the platform database (autocommit off)."""
    return psycopg.connect(dsn(), **kw)


@contextmanager
def transaction() -> Iterator[psycopg.Cursor]:
    with connect() as conn, conn.cursor() as cur:
        yield cur


def begin_batch(cur: psycopg.Cursor, source_system: str, arrival_path: str = "pull", notes: dict | None = None) -> int:
    cur.execute(
        "INSERT INTO stg.load_batch (source_system, arrival_path, notes) VALUES (%s, %s, %s) RETURNING batch_id",
        (source_system, arrival_path, json.dumps(notes) if notes else None),
    )
    return cur.fetchone()[0]


def finish_batch(cur: psycopg.Cursor, batch_id: int, row_count: int, status: str = "succeeded", notes: dict | None = None) -> None:
    cur.execute(
        "UPDATE stg.load_batch SET finished_at = now(), status = %s, row_count = %s, "
        "notes = coalesce(notes, '{}'::jsonb) || coalesce(%s::jsonb, '{}'::jsonb) WHERE batch_id = %s",
        (status, row_count, json.dumps(notes) if notes else None, batch_id),
    )


def require_env(name: str) -> str:
    v = os.environ.get(name)
    if not v:
        sys.exit(f"{name} is not set")
    return v

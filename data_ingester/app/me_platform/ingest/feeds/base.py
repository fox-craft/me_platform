"""
base.py — the feed-connector contract for register-type sources.

A feed connector is a class with a `table` (feed.<name>), a `columns` list and
an extract(since) -> iterable[dict]. load() wraps it: opens a stg.load_batch,
upserts rows keyed on source_record_id, stamps batch_id, finishes the batch.
Replacing a simulated feed with a real one (an HR export, a grants-system
API, the TAAT catalogue) means writing a new extract(); nothing else changes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Protocol

from me_platform import db


class Feed(Protocol):
    name: str
    table: str
    columns: list[str]

    def extract(self, since: str | None = None) -> Iterable[dict]: ...


@dataclass
class CsvFeed:
    """A simulated feed reading seed/registers/<table>.csv (from synth.registers)."""
    name: str
    table: str
    columns: list[str]
    path: str
    source_system: str = "synth:registers"
    boolean_cols: tuple[str, ...] = field(default_factory=tuple)

    def extract(self, since: str | None = None) -> Iterable[dict]:
        import csv
        with open(self.path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                row = {c: (r.get(c) or None) for c in self.columns}
                for b in self.boolean_cols:
                    if row.get(b) is not None:
                        row[b] = str(row[b]).lower() == "true"
                yield row


def load(feed, arrival_path: str = "file") -> int:
    cols = list(feed.columns)
    if "source_record_id" not in cols:
        raise ValueError(f"{feed.name}: feeds must carry source_record_id")
    placeholders = ", ".join(["%s"] * (len(cols) + 2))
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c != "source_record_id")
    sql = (f"INSERT INTO {feed.table} ({', '.join(cols)}, batch_id, source_system) VALUES ({placeholders}) "
           f"ON CONFLICT (source_record_id) DO UPDATE SET {updates}, batch_id = EXCLUDED.batch_id, extracted_at = now()")
    with db.connect() as conn, conn.cursor() as cur:
        batch_id = db.begin_batch(cur, f"feed:{feed.name}", arrival_path)
        n = 0
        try:
            for row in feed.extract():
                cur.execute(sql, [row.get(c) for c in cols] + [batch_id, getattr(feed, "source_system", feed.name)])
                n += 1
            db.finish_batch(cur, batch_id, n)
        except Exception as e:  # keep the failed batch visible in the monitor
            db.finish_batch(cur, batch_id, n, status="failed", notes={"error": str(e)})
            conn.commit()
            raise
        conn.commit()
    return n

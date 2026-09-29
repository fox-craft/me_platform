"""
python -m me_platform <command>   — the pipeline entry points in one place.

  migrate            apply db/migrations/*.sql in order (psql must be on PATH)
  seed               load seed/reference + baseline
  synth              generate all synthetic data (surveys → Kobo tables,
                     publications → seed/publications, registers → seed/registers,
                     access → seed/access) and expected values
  ingest             promote Kobo inbox, load register feeds, (WoS pull if configured)
  quality            run data-quality rules → kpi.finding
  engine             calculation run → kpi.kpi_value / program_result / alerts
  status             print stg.v_batch_status and the last calc_run
"""
from __future__ import annotations

import os
import subprocess
import sys

from me_platform import db

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def psql(*args: str) -> None:
    subprocess.run(["psql", db.dsn(), "-v", "ON_ERROR_STOP=1", "-q", *args], check=True, cwd=ROOT)


def migrate() -> None:
    d = os.path.join(ROOT, "db", "migrations")
    for f in sorted(os.listdir(d)):
        if f.endswith(".sql"):
            print("==", f)
            psql("-f", os.path.join(d, f))


def seed() -> None:
    psql("-f", os.path.join(ROOT, "seed", "load_reference.sql"))


def synth() -> None:
    from me_platform.synth import registers, surveys
    surveys.main()
    registers.main()
    subprocess.run([sys.executable, os.path.join(ROOT, "me_platform", "synth", "publications.py")], check=True, cwd=ROOT)
    subprocess.run([sys.executable, os.path.join(ROOT, "me_platform", "synth", "access.py")], check=True, cwd=ROOT)


def ingest() -> None:
    from me_platform.ingest.feeds import registers
    from me_platform.ingest.kobo import attachments, sync
    with db.connect() as conn:
        print(f"kobo inbox: promoted {sync.promote_inbox(conn)}")
        # Indexing reads the JSON already landed, so it needs no token and
        # cannot fail on a network. Fetching the bytes is the explicit step:
        #   python -m me_platform.ingest.kobo.attachments --download
        print(f"kobo attachments: indexed {attachments.index(conn)}")
    registers.load_all()


def quality() -> None:
    from me_platform.quality import run
    run.run()


def engine() -> None:
    from me_platform.engine import run
    run.run(sys.argv[2] if len(sys.argv) > 2 else None)


def status() -> None:
    with db.connect() as conn, conn.cursor() as cur:
        # max_latency is the deliverable-4 "near real time" number (submitted_at
        # -> fetched_at); on the push path promote_inbox carries the receiver's
        # received_at into fetched_at so it measures arrival, not promote time.
        cur.execute("SELECT source_system, arrival_path, status, row_count, finished_at, "
                    "max_latency, inbox_pending FROM stg.v_batch_status")
        for src, arrival, st, rows, fin, lag, pending in cur.fetchall():
            extra = f" latency={lag}" if lag is not None else ""
            extra += f" inbox_pending={pending}" if pending else ""
            print("batch  ", src, arrival, st, rows, fin, extra, sep=" ")
        cur.execute("SELECT calc_run_id, status, started_at, notes FROM kpi.calc_run ORDER BY calc_run_id DESC LIMIT 1")
        r = cur.fetchone()
        print("engine ", *(r or ("no runs yet",)))


COMMANDS = {"migrate": migrate, "seed": seed, "synth": synth, "ingest": ingest, "quality": quality, "engine": engine, "status": status}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(1)
    COMMANDS[sys.argv[1]]()

"""python -m kobo_pipeline <command>

  dump      Kobo submissions -> me.data_log, one atomic dump per project
  extract   latest dumps -> KPI outcomes (with trends) -> me.kpi_outcome as UNVERIFIED
  run       dump, then extract

Options: --project CODE (repeatable) limits to those projects; extract/run take
--dry-run (compute and print, write nothing) and --csv FILE (save the outcomes DataFrame).
Exit code 1 when any project or ProjectKpi failed.
"""
from __future__ import annotations

import argparse
import logging
import sys

from kobo_pipeline import config, db
from kobo_pipeline.dump import dump
from kobo_pipeline.outcomes import extract, write


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="kobo_pipeline", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("dump", "extract", "run"))
    parser.add_argument("--project", action="append", dest="projects", metavar="CODE")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--csv", metavar="FILE")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = config.load()
    failed = False

    with db.connect(settings.pg_dsn) as conn:
        if args.command in ("dump", "run"):
            report = dump(conn, settings, args.projects)
            total = sum(n for assets in report.dumped.values() for n in assets.values())
            print(f"dump: {len(report.dumped)} projects, {total} submissions stored; {len(report.failed)} failed")
            failed |= bool(report.failed)

        if args.command in ("extract", "run"):
            report = extract(conn, args.projects)
            if args.csv:
                report.outcomes.to_csv(args.csv, index=False)
                print(f"extract: outcomes written to {args.csv}")
            if args.dry_run:
                print(report.outcomes.drop(columns=["kpi_id", "program_id", "project_id", "dataset_id"],
                                           errors="ignore").to_string(max_rows=40))
                print(f"extract (dry run): {len(report.outcomes)} outcomes computed, nothing written")
            else:
                write(conn, report)
                print(f"extract: {report.written} outcomes written, {report.replaced} earlier unverified "
                      f"replaced, {report.skipped_existing} skipped (cell already verified or entered manually)")
            print(f"extract: {len(report.failed)} ProjectKpis failed")
            failed |= bool(report.failed)

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

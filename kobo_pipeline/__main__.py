"""python -m kobo_pipeline <command>

  dump      Kobo submissions -> data_log, one atomic dump per project
  extract   latest dumps -> KPI outcomes (with trends) -> kpi_outcome as UNVERIFIED
  geom      latest dumps -> one submission row each (point, KPIs, admin areas) for the map
  run       dump, extract, geom, then prune
  prune     delete the data logs a newer dump has replaced, keeping those outcomes or map points still use
            (--dry-run counts them and deletes nothing)
  preview   what mapped indicators would produce, and what happens to the records; writes nothing and
            prints no personal data. From the database (--project, optionally --kpi), or offline with
            --mapping FILE (a mapping document) and --submissions FILE (a JSON array of submissions)
  synth     synthetic submissions (data_log, one KPI per submission) and targets/baselines, no Kobo needed
  demo      synth, geom, extract and verify the earlier years: a deployment's synthetic performance data

Options: --project CODE (repeatable) limits to those projects; extract/run take
--dry-run (compute and print, write nothing) and --csv FILE (save the outcomes DataFrame).
synth/demo options: --from YEAR (default 2023) --to YEAR (2026) --until YYYY-MM-DD (today) --seed N --scale X
(volume, default 1) and, for demo, --verify-before YEAR (default: the current year; 0 leaves everything UNVERIFIED).
Re-running replaces the synthetic data of the selected projects only.
Exit code 1 when any project or ProjectKpi failed.
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import date

from kobo_pipeline import config, db, preview
from kobo_pipeline.dump import dump
from kobo_pipeline.extract_geom import extract_geom
from kobo_pipeline.prune import prune
from kobo_pipeline.outcomes import extract, write
from kobo_pipeline.synth import synthesize


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="kobo_pipeline", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("dump", "extract", "geom", "run", "synth", "demo", "preview", "prune"))
    parser.add_argument("--project", action="append", dest="projects", metavar="CODE")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--csv", metavar="FILE")
    parser.add_argument("--kpi", metavar="CODE")
    parser.add_argument("--mapping", metavar="FILE")
    parser.add_argument("--submissions", metavar="FILE")
    parser.add_argument("--from", dest="year_from", type=int, default=2023)
    parser.add_argument("--to", dest="year_to", type=int, default=2026)
    parser.add_argument("--until", type=date.fromisoformat, default=None)
    parser.add_argument("--seed", type=int, default=20261019)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--verify-before", type=int, default=None)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if args.command == "preview" and (args.mapping or args.submissions):
        if not (args.mapping and args.submissions):
            parser.error("--mapping and --submissions go together")
        return preview.offline(args.mapping, args.submissions)
    settings = config.load()
    failed = False

    with db.connect(settings.pg_dsn) as conn:
        if args.command in ("synth", "demo"):
            report = synthesize(conn, args.projects, (args.year_from, args.year_to), args.until, args.seed,
                                args.scale, args.dry_run)
            print(f"synth: {report.submissions} submissions for {len(report.projects)} projects, "
                  f"{report.targets} targets/baselines{' (dry run)' if args.dry_run else ''}")
            for code, why in report.skipped.items():
                print(f"synth: {code} skipped: {why}")
            failed |= bool(report.skipped) and not report.projects

        if args.command == "preview":
            return preview.from_database(conn, args.projects, args.kpi)

        if args.command in ("dump", "run"):
            report = dump(conn, settings, args.projects)
            total = sum(n for assets in report.dumped.values() for n in assets.values())
            print(f"dump: {len(report.dumped)} projects, {total} submissions stored; {len(report.failed)} failed")
            failed |= bool(report.failed)

        if args.command in ("extract", "run", "demo"):
            report = extract(conn, args.projects)
            if args.csv:
                report.outcomes.drop(columns=["lineage"], errors="ignore").to_csv(args.csv, index=False)
                print(f"extract: outcomes written to {args.csv}")
            if args.dry_run:
                print(report.outcomes.drop(columns=["kpi_id", "program_id", "project_id", "dataset_id", "lineage"],
                                           errors="ignore").to_string(max_rows=40))
                print(f"extract (dry run): {len(report.outcomes)} outcomes computed, nothing written")
            else:
                write(conn, report)
                print(f"extract: {report.written} outcomes written, {report.replaced} earlier unverified "
                      f"replaced, {report.skipped_existing} skipped (cell already verified or entered manually), "
                      f"{report.skipped_rejected} kept out (rejected, data unchanged)")
                if report.changed_reviewed:
                    print(f"extract: {report.changed_reviewed} reviewed outcomes no longer match the data: "
                          "see their pending value")
            print(f"extract: {len(report.failed)} ProjectKpis failed")
            failed |= bool(report.failed)
            if args.command == "demo" and not args.dry_run:
                cutoff = (args.until or date.today()).year if args.verify_before is None else args.verify_before
                if cutoff:
                    print(f"demo: {db.verify_outcomes_before(conn, cutoff)} synthetic outcomes before {cutoff} marked VERIFIED")

        if args.command in ("geom", "run", "demo"):
            report = extract_geom(conn, projects=args.projects, dry_run=args.dry_run)
            print(f"geom: {sum(report.stored.values())} submissions stored for {len(report.stored)} dumps "
                  f"({report.with_point} with a point); {len(report.failed)} dumps failed")
            failed |= bool(report.failed)

        if args.command in ("prune", "run"):
            report = prune(conn, args.projects, args.dry_run)
            print(f"prune: {report.deleted} superseded data logs {'would be ' if args.dry_run else ''}deleted, "
                  f"{report.referenced} kept because outcomes or map points refer to them")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

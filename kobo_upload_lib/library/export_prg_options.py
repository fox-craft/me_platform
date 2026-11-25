#!/usr/bin/env python3
"""Write prg_options/{kpis,programs,projects}.csv from the platform's database, so the cascade of block 27 PRG
(KPI -> programmes linked to it -> projects of the programme) follows what is configured in the platform.

  kpis.csv       every KPI (code, name)
  programs.csv   every programme with kpi_codes = the KPIs linked to it (Programs -> linked KPIs; table program_kpi);
                 a programme with no KPI gets 'none': it is offered under no KPI
  projects.csv   every project with program_codes = the programmes it belongs to (table project_program, plus the
                 programmes it reports KPIs under, table project_kpi); a project with no programme gets 'none'

Run it against the platform database (the same PostGIS the API uses), then rebuild and reload the block:

    export PG_DSN=postgresql://user:password@host:5432/dbname      # read-only access is enough
    python3 export_prg_options.py [--dry-run]
    python3 build_prg_block.py
    # (the block is written straight into ../vocabulary/v1.2/library-blocks/), then load it
    python3 load_library_version.py load 1.2.0 --only PRG --replace

Needs psql on PATH (PostgreSQL client 12 or later). Deleted rows (deleted = true) are skipped.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "vocabulary", "v1.2", "prg_options")
LIVE = "coalesce({a}.deleted, false) = false"

QUERIES = {
    "kpis.csv": """
        SELECT k.code, k.name FROM kpi k WHERE %s ORDER BY k.code""" % LIVE.format(a="k"),
    "programs.csv": """
        SELECT p.code, p.name,
               coalesce(string_agg(DISTINCT k.code, ' ' ORDER BY k.code) FILTER (WHERE k.code IS NOT NULL), 'none') AS kpi_codes
        FROM program p
        LEFT JOIN program_kpi pk ON pk.program_id = p.id AND %s
        LEFT JOIN kpi k ON k.id = pk.kpi_id AND %s
        WHERE %s
        GROUP BY p.code, p.name ORDER BY p.code""" % (LIVE.format(a="pk"), LIVE.format(a="k"), LIVE.format(a="p")),
    "projects.csv": """
        SELECT pr.code, pr.name,
               coalesce(string_agg(DISTINCT g.code, ' ' ORDER BY g.code) FILTER (WHERE g.code IS NOT NULL), 'none') AS program_codes
        FROM project pr
        LEFT JOIN (SELECT project_id, program_id FROM project_program
                   UNION
                   SELECT x.project_id, x.program_id FROM project_kpi x WHERE %s) link ON link.project_id = pr.id
        LEFT JOIN program g ON g.id = link.program_id AND %s
        WHERE %s
        GROUP BY pr.code, pr.name ORDER BY pr.code""" % (LIVE.format(a="x"), LIVE.format(a="g"), LIVE.format(a="pr")),
}


def main():
    dsn = os.environ.get("PG_DSN")
    if not dsn:
        sys.exit("Set PG_DSN to the platform database, e.g. postgresql://user:password@host:5432/dbname")
    dry = "--dry-run" in sys.argv
    for name, sql in QUERIES.items():
        res = subprocess.run(["psql", dsn, "--csv", "-v", "ON_ERROR_STOP=1", "-c", sql], capture_output=True, text=True)
        if res.returncode:
            sys.exit(f"{name}: {res.stderr.strip()}")
        lines = res.stdout.strip().splitlines()
        print(f"{name}: {len(lines) - 1} rows")
        if not dry:
            with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as fh:
                fh.write(res.stdout.replace("\r\n", "\n").rstrip("\n") + "\n")
    print("dry run: nothing written" if dry else f"written to {OUT}; now run build_prg_block.py")


if __name__ == "__main__":
    main()

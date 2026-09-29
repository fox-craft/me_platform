#!/usr/bin/env python3
"""Submission geopoints -> me.data_log.geom (PostGIS MultiPoint, SRID 4326).

A data_log row is one dump of an asset, so its geom collects one point per submission
that has a usable geopoint. A submission's point is, in order of preference:

  1. --question (full path "location/loc_gps" or bare name "loc_gps"), when given
  2. the first answer in the --block group (default "location") that parses as a geopoint
  3. Kobo's _geolocation [lat, lon]

A Kobo geopoint answer is "lat lon [alt [accuracy]]". Points outside lat/lon range and
0,0 (a device without a fix) are skipped. Repeat groups are not searched.

By default only live rows whose geom is still NULL are processed, so it is safe to run
after every dump; --all recomputes every row. Rows with no usable point stay NULL.

Standalone: needs only psycopg and PG_DSN (environment or ./.env). The geom column must
exist (the backend's DataLog entity creates it), e.g.
  ALTER TABLE me.data_log ADD COLUMN geom geometry(MultiPoint, 4326);

  python scripts/extract_geom.py                         # every data_log without geom
  python scripts/extract_geom.py --project PROSSIVA --all
  python scripts/extract_geom.py --dataset <data_log id>  # e.g. right after a dump
  python scripts/extract_geom.py --dry-run               # parse and report, write nothing
"""
from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

AUDITOR = "extract-geom"
SRID = 4326


@dataclass
class GeomReport:
    updated: dict[str, int] = field(default_factory=dict)  # data_log id -> points
    empty: list[str] = field(default_factory=list)          # rows with no usable point
    skipped_points: int = 0                                  # submissions without a usable point


def load_dotenv(path: Path = Path(".env")) -> None:
    """Load KEY=VALUE lines from .env without overriding variables already set."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _valid(lat: float, lon: float) -> bool:
    return -90 <= lat <= 90 and -180 <= lon <= 180 and (lat, lon) != (0, 0)


def parse_geopoint(value: Any) -> tuple[float, float] | None:
    """(lat, lon) from a Kobo geopoint answer "lat lon alt acc" or a [lat, lon] pair."""
    if isinstance(value, str):
        parts = value.split()
    elif isinstance(value, (list, tuple)):
        parts = list(value)
    else:
        return None
    if len(parts) < 2:
        return None
    try:
        lat, lon = float(parts[0]), float(parts[1])
    except (TypeError, ValueError):
        return None
    return (lat, lon) if _valid(lat, lon) else None


def submission_point(sub: dict[str, Any], block: str, question: str | None) -> tuple[float, float] | None:
    if question:
        for path, value in sub.items():
            if path == question or path.rsplit("/", 1)[-1] == question.rsplit("/", 1)[-1]:
                if (point := parse_geopoint(value)) is not None:
                    return point
    for path, value in sub.items():
        if block in path.split("/")[:-1] and (point := parse_geopoint(value)) is not None:
            return point
    return parse_geopoint(sub.get("_geolocation"))


def geom_column_exists(conn: psycopg.Connection) -> bool:
    return conn.execute(
        """
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'me' AND table_name = 'data_log' AND column_name = 'geom'
        """
    ).fetchone() is not None


def select_rows(conn: psycopg.Connection, dataset_ids: list[UUID], projects: list[str],
                recompute: bool, has_geom: bool) -> list[dict[str, Any]]:
    """Ids of the data_log rows to process (data is fetched one row at a time)."""
    return conn.execute(
        f"""
        SELECT d.id, d.asset_uid, p.code AS project_code
        FROM me.data_log d
        LEFT JOIN me.project p ON p.id = d.project_id
        WHERE d.deleted_date IS NULL
          AND (cardinality(%(ids)s::uuid[]) = 0 OR d.id = ANY(%(ids)s::uuid[]))
          AND (cardinality(%(codes)s::text[]) = 0 OR p.code = ANY(%(codes)s::text[]))
          {"" if recompute or not has_geom else "AND d.geom IS NULL"}
        ORDER BY d.id
        """,
        {"ids": dataset_ids, "codes": projects},
    ).fetchall()


def update_geom(conn: psycopg.Connection, dataset_id: UUID, points: list[tuple[float, float]]) -> None:
    conn.execute(
        """
        UPDATE me.data_log
        SET geom = CASE WHEN cardinality(%(lons)s::float8[]) = 0 THEN NULL ELSE
                ST_SetSRID(ST_Multi(ST_Collect(ARRAY(
                    SELECT ST_MakePoint(lon, lat)
                    FROM unnest(%(lons)s::float8[], %(lats)s::float8[]) AS t(lon, lat)))), %(srid)s)
                END,
            last_modified_by = %(auditor)s, last_modified_date = now()
        WHERE id = %(id)s
        """,
        {"id": dataset_id, "lons": [p[1] for p in points], "lats": [p[0] for p in points],
         "srid": SRID, "auditor": AUDITOR},
    )


def extract_geom(conn: psycopg.Connection, dataset_ids: list[UUID] | None = None,
                 projects: list[str] | None = None, recompute: bool = False,
                 block: str = "location", question: str | None = None,
                 dry_run: bool = False) -> GeomReport:
    """Build and store each selected data_log's MultiPoint. Callable from the pipeline
    after a dump with the new dataset ids."""
    has_geom = geom_column_exists(conn)
    if not has_geom and not dry_run:
        raise SystemExit("me.data_log.geom does not exist yet: add it to the backend's DataLog entity "
                         "(or ALTER TABLE me.data_log ADD COLUMN geom geometry(MultiPoint, 4326))")
    report = GeomReport()
    for row in select_rows(conn, dataset_ids or [], projects or [], recompute, has_geom):
        data = conn.execute("SELECT data FROM me.data_log WHERE id = %s", (row["id"],)).fetchone()["data"] or []
        points = [p for sub in data if (p := submission_point(sub, block, question)) is not None]
        report.skipped_points += len(data) - len(points)
        if not dry_run:
            update_geom(conn, row["id"], points)
        if points:
            report.updated[str(row["id"])] = len(points)
        else:
            report.empty.append(str(row["id"]))
        print(f"{row['project_code']}: data_log {row['id']} (asset {row['asset_uid']}): "
              f"{len(points)} of {len(data)} submissions with a point{' (dry run)' if dry_run else ''}")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", action="append", dest="projects", default=[], metavar="CODE",
                    help="limit to this project's dumps (repeatable)")
    ap.add_argument("--dataset", action="append", dest="datasets", default=[], type=UUID, metavar="ID",
                    help="limit to this data_log id (repeatable)")
    ap.add_argument("--all", action="store_true", help="recompute rows that already have a geom")
    ap.add_argument("--block", default="location", help="group holding the geopoint (default location)")
    ap.add_argument("--question", help="geopoint question, full path or bare name (default: first in --block)")
    ap.add_argument("--dry-run", action="store_true", help="parse and report, write nothing")
    args = ap.parse_args(argv)

    load_dotenv()
    dsn = os.environ.get("PG_DSN")
    if not dsn:
        sys.exit("PG_DSN is not set (environment or .env)")

    with psycopg.connect(dsn, autocommit=True, row_factory=dict_row) as conn:
        report = extract_geom(conn, args.datasets, args.projects, args.all, args.block,
                              args.question, args.dry_run)
    points = sum(report.updated.values())
    verb = "would get" if args.dry_run else "updated with"
    print(f"{len(report.updated)} data_log rows {verb} a geom ({points} points); "
          f"{len(report.empty)} without any usable point; {report.skipped_points} submissions skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main())

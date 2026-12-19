"""Operation 3: explode each dump's submissions into `submission` rows (PostGIS points).

A data_log row is one dump of an asset. This turns its submissions into one `submission` row
each, which the backend serves as GeoJSON / vector tiles (GET /v2/submissions/...) and the map
filters like the dashboards. A row holds:

  dataset_id, submission_id (Kobo _id, else _uuid), submission_uuid, submission_time
  project_id, program_id   those of the dump
  kpi_id                   the one KPI the submission reports on, as the survey administrator selected
                           it: the answer of the KPI question (dataSourceConfig.kpiQuestion of a
                           ProjectKpi, else a question called kpi / kpi_code / selected_kpi /
                           reporting_kpi, or ending _kpi / _kpi_code) matched to the code or id of
                           the asset's KPIs. Without such an answer, the KPI whose block the
                           submission answered, when that is exactly one; otherwise NULL
  admin0_en, region, admin1_en, admin2_en
                           from the questions the ProjectKpis' adminMappings name (admin0_en /
                           region / admin1_en / admin2_en, choiceLabels applied); admin levels
                           nobody maps fall back to a question called adm0 / adm1 / adm2
  geom                     Point (SRID 4326), NULL when there is no usable geopoint. In order of
                           preference: --question, the first geopoint answer in the --block group
                           (default "location"), Kobo's _geolocation [lat, lon]

A geopoint answer is "lat lon [alt [accuracy]]". Points outside lat/lon range and 0,0 (a
device without a fix) are not used. Repeat groups are not searched.

Only the newest dump of each project asset is exploded (older dumps repeat its submissions); its
rows replace those of the dump's own earlier run and of older dumps of the asset. By default
dumps that already have rows are skipped, so it is safe to run after every dump; --all rebuilds.

  python -m kobo_pipeline geom                         # newest dumps without submission rows
  python -m kobo_pipeline.extract_geom --project NEXTGEN --all
  python -m kobo_pipeline.extract_geom --dataset <data_log id>
  python -m kobo_pipeline.extract_geom --dry-run       # parse and report, write nothing
Needs the backend to have created the `submission` table (start it once) and PG_DSN.
"""
from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import psycopg

from kobo_pipeline import config, db, engine, geo, mapping
from kobo_pipeline.outcomes import only_country
from kobo_pipeline.extract import KpiSource, selects
from kobo_pipeline.submissions import RowReader

log = logging.getLogger(__name__)

ADMIN_LEVELS = ("admin0_en", "region", "admin1_en", "admin2_en")


def _kpi_value(src: KpiSource | mapping.Mapping) -> str:
    return (getattr(src, "kpi_value", None) or "").strip().lower()


def _selects(sub: dict[str, Any], src: KpiSource | mapping.Mapping) -> bool:
    if isinstance(src, mapping.Mapping):
        try:
            return engine.selects(sub, src)
        except mapping.MappingError:
            return False
    return selects(sub, src)
# fallback question names per level, matched against the bare question name ("adm/adm_adm1" -> "adm_adm1")
ADMIN_FALLBACKS = {"admin0_en": ("adm0",), "admin1_en": ("adm1",), "admin2_en": ("adm2",)}


@dataclass
class GeomReport:
    stored: dict[str, int] = field(default_factory=dict)  # data_log id -> submissions stored
    with_point: int = 0                                     # submissions with a usable geopoint
    without_id: int = 0                                     # submissions skipped: no _id and no _uuid
    failed: dict[str, str] = field(default_factory=dict)   # data_log id -> error


@dataclass(frozen=True)
class AssetConfig:
    """What the ProjectKpis of one project asset say about its submissions."""
    kpis: tuple[tuple[UUID, str, KpiSource], ...] = ()  # (kpi id, kpi code, extraction settings)
    kpi_question: str | None = None
    admin: dict[str, str] = field(default_factory=dict)  # level -> question
    labels: dict[str, dict[str, str]] = field(default_factory=dict)  # question -> {code: label}
    countries: frozenset[str] = frozenset()  # admin0 questions of mappings: answers are country codes or names
    default_country: str | None = None       # a mapped form with no country question: the mapping's or project's

    @classmethod
    def from_project_kpis(cls, pks: list[dict[str, Any]]) -> AssetConfig:
        kpis: list[tuple[UUID, str, KpiSource]] = []
        kpi_question: str | None = None
        admin: dict[str, str] = {}
        labels: dict[str, dict[str, str]] = {}
        countries: set[str] = set()
        default_country: str | None = None
        for pk in pks:
            if pk.get("mapping"):
                try:
                    spec = mapping.parse(pk["mapping"])
                except mapping.MappingError as e:
                    log.warning("%s/%s: KPI not linked to its submissions: %s", pk["project_code"], pk["kpi_code"], e)
                    continue
                for level, question in (("admin0_en", spec.country_field), ("region", spec.region_field),
                                        ("admin1_en", spec.admin1_field)):
                    # the map holds one row per submission, so only answers given once per submission
                    if question and not (spec.unit_path and question.startswith(spec.unit_path + "/")):
                        admin.setdefault(level, question)
                if spec.country_field:
                    countries.add(spec.country_field)
                for level, question in (("country", spec.country_field), ("region", spec.region_field),
                                        ("admin1", spec.admin1_field)):
                    if question and level in spec.geography_labels:
                        labels.setdefault(question, spec.geography_labels[level])
                default_country = default_country or spec.default_country or only_country(pk.get("project_countries"))
                if all(kpi_id != pk["kpi_id"] for kpi_id, _, _ in kpis):
                    kpis.append((pk["kpi_id"], pk["kpi_code"], spec))
                continue
            mappings = (pk.get("disaggregator_config") or {}).get("adminMappings") or {}
            for level in ADMIN_LEVELS:
                if mappings.get(level):
                    admin.setdefault(level, mappings[level])
            kpi_question = kpi_question or (pk.get("data_source_config") or {}).get("kpiQuestion")
            for question, by_code in ((pk.get("data_source_config") or {}).get("choiceLabels") or {}).items():
                labels.setdefault(question, by_code)
            try:
                src = KpiSource.from_project_kpi(pk)
            except ValueError as e:  # a misconfigured KPI must not stop the points
                log.warning("%s/%s: KPI not linked to its submissions: %s", pk["project_code"], pk["kpi_code"], e)
                continue
            if all(kpi_id != pk["kpi_id"] for kpi_id, _, _ in kpis):
                kpis.append((pk["kpi_id"], pk["kpi_code"], src))
        return cls(tuple(kpis), kpi_question, admin, labels, frozenset(countries), default_country)


# ---------------------------------------------------------------- one submission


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


def parse_time(value: Any) -> datetime | None:
    """Kobo's _submission_time ("2025-03-04T10:00:00", with or without offset) as UTC."""
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _answer(reader: RowReader, question: str | None, labels: dict[str, dict[str, str]]) -> str | None:
    value = reader.get(question)
    if value is None or value == "":
        return None
    return labels.get(question or "", {}).get(str(value), str(value))


def _fallback_question(sub: dict[str, Any], names: tuple[str, ...]) -> str | None:
    for path in sub:
        bare = path.rsplit("/", 1)[-1]
        if bare in names or any(bare.endswith(f"_{n}") for n in names):
            return path
    return None


def admin_areas(sub: dict[str, Any], cfg: AssetConfig) -> dict[str, str | None]:
    reader = RowReader(sub, "")
    areas: dict[str, str | None] = {}
    for level in ADMIN_LEVELS:
        question = cfg.admin.get(level) or _fallback_question(sub, ADMIN_FALLBACKS.get(level, ()))
        areas[level] = _answer(reader, question, cfg.labels)
        if level == "admin0_en" and question in cfg.countries:
            country = geo.find_country(areas[level])
            if country:
                areas[level] = country.name
                if "region" not in cfg.admin:
                    areas["region"] = country.region
    if areas["admin0_en"] is None and cfg.default_country:
        country = geo.find_country(cfg.default_country)
        areas["admin0_en"] = country.name if country else cfg.default_country
        if country and "region" not in cfg.admin:
            areas["region"] = country.region
    if areas["region"] is None and "region" not in cfg.admin and (cfg.countries or cfg.default_country):
        country = geo.find_country(areas["admin0_en"])
        areas["region"] = country.region if country else None
    return areas


KPI_QUESTIONS = ("kpi", "kpi_code", "selected_kpi", "reporting_kpi")


def selected_kpi(sub: dict[str, Any], cfg: AssetConfig) -> UUID | None:
    """The one KPI the submission reports on (see the module docstring)."""
    answer = RowReader(sub, "").get(cfg.kpi_question)
    if answer in (None, ""):
        for path in sub:
            bare = path.rsplit("/", 1)[-1]
            if bare in KPI_QUESTIONS or bare.endswith(("_kpi", "_kpi_code")):
                answer = sub[path]
                break
    if answer not in (None, ""):
        wanted = str(answer).strip().lower()
        for kpi_id, code, src in cfg.kpis:
            if wanted in (str(kpi_id).lower(), code.lower(), _kpi_value(src) or code.lower()):
                return kpi_id
    candidates = [kpi_id for kpi_id, _, src in cfg.kpis if _selects(sub, src)]
    return candidates[0] if len(candidates) == 1 else None


def submission_row(index: int, sub: dict[str, Any], cfg: AssetConfig, block: str,
                   question: str | None) -> dict[str, Any] | None:
    """The `submission` columns for one submission; None when it has no id to refer to it by."""
    kobo_id, uuid = sub.get("_id"), sub.get("_uuid")
    submission_id = str(kobo_id) if kobo_id not in (None, "") else (str(uuid) if uuid else None)
    if submission_id is None:
        return None
    point = submission_point(sub, block, question)
    return {
        "submission_id": submission_id,
        "submission_uuid": str(uuid) if uuid else None,
        "submission_time": parse_time(sub.get("_submission_time")),
        "submission_index": index,
        "kpi_id": selected_kpi(sub, cfg),
        "lat": point[0] if point else None,
        "lon": point[1] if point else None,
        **admin_areas(sub, cfg),
    }


def explode(data: list[dict[str, Any]], cfg: AssetConfig, block: str = "location",
            question: str | None = None) -> tuple[list[dict[str, Any]], int]:
    """(rows, submissions skipped for lack of an id); a repeated id keeps its first submission."""
    rows, seen, skipped = [], set(), 0
    for index, sub in enumerate(data):
        row = submission_row(index, sub, cfg, block, question)
        if row is None:
            skipped += 1
        elif row["submission_id"] not in seen:
            seen.add(row["submission_id"])
            rows.append(row)
    return rows, skipped


# ---------------------------------------------------------------- the run


def extract_geom(conn: psycopg.Connection, dataset_ids: list[UUID] | None = None,
                 projects: list[str] | None = None, recompute: bool = False,
                 block: str = "location", question: str | None = None,
                 dry_run: bool = False) -> GeomReport:
    """Explode the selected dumps into submission rows. Callable from the pipeline after a dump."""
    if not db.submission_table_exists(conn):
        raise SystemExit("the submission table does not exist yet: start the backend once so Hibernate creates it")
    report = GeomReport()
    ids = dataset_ids or []
    pks_by_asset: dict[tuple, list[dict[str, Any]]] = {}
    for pk in db.project_kpis(conn, projects):
        pks_by_asset.setdefault((pk["project_id"], pk["asset_uid"]), []).append(pk)

    for dump in db.dumps_to_explode(conn, ids, projects or [], only_missing=not recompute and not ids):
        label = f"{dump['project_code']}: data_log {dump['id']} (asset {dump['asset_uid']})"
        try:
            cfg = AssetConfig.from_project_kpis(pks_by_asset.get((dump["project_id"], dump["asset_uid"]), []))
            rows, skipped = explode(db.data_log_data(conn, dump["id"]), cfg, block, question)
            rows = [{**r, "program_id": dump["program_id"]} for r in rows]
            if not dry_run:
                db.replace_submissions(conn, dump["id"], dump["project_id"], dump["asset_uid"], rows)
        except Exception as e:  # one dump's failure must not stop the others
            log.error("%s: failed: %s", label, e)
            report.failed[str(dump["id"])] = str(e)
            continue
        located = sum(r["lat"] is not None for r in rows)
        report.stored[str(dump["id"])] = len(rows)
        report.with_point += located
        report.without_id += skipped
        print(f"{label}: {len(rows)} submissions, {located} with a point, "
              f"{sum(r['kpi_id'] is not None for r in rows)} with a KPI{' (dry run)' if dry_run else ''}")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", action="append", dest="projects", default=[], metavar="CODE",
                    help="limit to this project's dumps (repeatable)")
    ap.add_argument("--dataset", action="append", dest="datasets", default=[], type=UUID, metavar="ID",
                    help="this data_log id, whether or not it is the newest dump (repeatable)")
    ap.add_argument("--all", action="store_true", help="rebuild dumps that already have submission rows")
    ap.add_argument("--block", default="location", help="group holding the geopoint (default location)")
    ap.add_argument("--question", help="geopoint question, full path or bare name (default: first in --block)")
    ap.add_argument("--dry-run", action="store_true", help="parse and report, write nothing")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    with db.connect(config.load().pg_dsn) as conn:
        report = extract_geom(conn, args.datasets, args.projects, args.all, args.block, args.question, args.dry_run)
    total = sum(report.stored.values())
    verb = "would be stored" if args.dry_run else "stored"
    print(f"{total} submissions {verb} for {len(report.stored)} dumps ({report.with_point} with a point); "
          f"{report.without_id} skipped without an id; {len(report.failed)} dumps failed")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())

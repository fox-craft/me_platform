"""Operation 2: extract KPI outcomes from the latest dumps and write them as UNVERIFIED."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pandas as pd
import psycopg

from kobo_pipeline import db
from kobo_pipeline.extract import KpiSource, aggregate, build_frame, to_decimal
from kobo_pipeline.trends import add_trends

log = logging.getLogger(__name__)

GROUP_KEYS = ("kpi_id", "program_id", "project_id")


@dataclass
class ExtractReport:
    outcomes: pd.DataFrame = field(default_factory=pd.DataFrame)
    processed_groups: set[tuple] = field(default_factory=set)  # successful groups, including empty results
    written: int = 0
    replaced: int = 0
    skipped_existing: int = 0
    failed: dict[str, str] = field(default_factory=dict)  # "PROJECT/KPI" -> error


def extract(conn: psycopg.Connection, project_codes: list[str] | None = None) -> ExtractReport:
    """Every ProjectKpi's outcomes, with trends, in one DataFrame (nothing written)."""
    report = ExtractReport()
    frames = []
    incomplete_groups = set()
    for pk in db.project_kpis(conn, project_codes):
        label = f"{pk['project_code']}/{pk['kpi_code']}"
        group = tuple(pk[key] for key in GROUP_KEYS)
        try:
            dump = db.latest_data_log(conn, pk["project_id"], pk["asset_uid"])
            if dump is None:
                log.warning("%s: no dump of asset %s yet, run `dump` first", label, pk["asset_uid"])
                incomplete_groups.add(group)
                continue
            src = KpiSource.from_project_kpi(pk)
            outcomes = aggregate(build_frame(dump["data"], src), src)
            outcomes["value"] = outcomes["value"].map(to_decimal)
            outcomes = add_trends(outcomes, db.targets_baselines(conn, pk["kpi_id"], pk["program_id"], pk["project_id"]))
            outcomes = outcomes.assign(kpi_id=pk["kpi_id"], program_id=pk["program_id"], project_id=pk["project_id"],
                                       dataset_id=dump["id"], project_code=pk["project_code"], kpi_code=pk["kpi_code"])
            log.info("%s: %d outcomes from %s", label, len(outcomes), dump["id"])
            frames.append((group, outcomes))
            report.processed_groups.add(group)
        except Exception as e:
            log.error("%s: extraction failed: %s", label, e)
            report.failed[label] = str(e)
            incomplete_groups.add(group)
    # A group may have several sources: preserve its previous output if any source is incomplete.
    report.processed_groups.difference_update(incomplete_groups)
    frames = [outcomes for group, outcomes in frames if group not in incomplete_groups]
    if frames:
        report.outcomes = _drop_duplicate_cells(pd.concat(frames, ignore_index=True))
    return report


def write(conn: psycopg.Connection, report: ExtractReport) -> ExtractReport:
    """Replace earlier unverified pipeline outcomes with the new ones, all in one transaction.
    Cells that already hold a verified (or manually entered) outcome are skipped."""
    if not report.processed_groups:
        return report
    groups = {} if report.outcomes.empty else {
        key: group for key, group in report.outcomes.groupby(list(GROUP_KEYS), sort=False)
    }
    with conn.transaction():
        for kpi_id, program_id, project_id in sorted(report.processed_groups):
            report.replaced += db.delete_pipeline_unverified(conn, kpi_id, program_id, project_id)
            group = groups.get((kpi_id, program_id, project_id))
            if group is None:
                continue
            existing = db.existing_cells(conn, kpi_id, program_id, project_id)
            rows = [_db_row(r) for r in group.to_dict("records")]
            fresh = [r for r in rows if db.cell_key(r) not in existing]
            report.skipped_existing += len(rows) - len(fresh)
            report.written += db.insert_outcomes(conn, fresh)
    return report


def _drop_duplicate_cells(outcomes: pd.DataFrame) -> pd.DataFrame:
    """Two ProjectKpis for the same project, program and KPI would produce the same cells."""
    keys = outcomes.apply(lambda r: (r["kpi_id"], r["program_id"], r["project_id"], db.cell_key(r)), axis=1)
    duplicated = keys.duplicated()
    if duplicated.any():
        log.warning("%d outcome rows dropped: another ProjectKpi of the same project/program/KPI "
                    "already produced the same period, admin area and disaggregate", int(duplicated.sum()))
    return outcomes[~duplicated].reset_index(drop=True)


def _db_row(r: dict) -> dict:
    def clean(v):
        return None if v is None or (not isinstance(v, (dict, list)) and pd.isna(v)) else v
    return {
        "kpi_id": r["kpi_id"], "program_id": r["program_id"], "project_id": r["project_id"],
        "period_year": int(r["period_year"]), "period_quarter": clean(r["period_quarter"]),
        "period_month": None if clean(r["period_month"]) is None else int(r["period_month"]),
        "admin0_en": clean(r["admin0_en"]), "region": clean(r["region"]), "admin1_en": clean(r["admin1_en"]),
        "disaggregate": r["disaggregate"] or {}, "value": r["value"], "dataset_id": r["dataset_id"],
        "progress": clean(r["progress"]), "variance": clean(r["variance"]), "on_track": clean(r["on_track"]),
    }

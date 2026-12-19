"""Operation 2: extract KPI outcomes from the latest dumps and write them as UNVERIFIED.

The ProjectKpis of one KPI, programme and project are one *indicator*. Those with a mapping
document are its sources, pooled and computed together (engine.py); the others are extracted block
by block (extract.py). An indicator any of whose sources fails is left exactly as it was.
"""
from __future__ import annotations

import logging
import os
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

import pandas as pd
import psycopg

from kobo_pipeline import db, engine, mapping
from kobo_pipeline.extract import KpiSource, aggregate, build_frame, to_decimal
from kobo_pipeline.trends import add_trends

log = logging.getLogger(__name__)

GROUP_KEYS = ("kpi_id", "program_id", "project_id")


@dataclass
class ExtractReport:
    outcomes: pd.DataFrame = field(default_factory=pd.DataFrame)
    written: int = 0
    replaced: int = 0
    skipped_existing: int = 0
    skipped_rejected: int = 0     # rejected before, and the data still says the same
    changed_reviewed: int = 0     # verified/flagged outcomes the data now disagrees with (pending_value)
    failed: dict[str, str] = field(default_factory=dict)  # "PROJECT/KPI" -> error
    runs: dict[str, engine.Report] = field(default_factory=dict)  # "PROJECT/KPI" -> what happened (mapped)
    # mapped indicators computed in full: their earlier unverified rows go even when there are no new ones
    computed: list[tuple] = field(default_factory=list)
    counting: set[tuple] = field(default_factory=set)  # of those, the counts and sums: no records means 0


def only_country(countries) -> str | None:
    """The project's country when it works in exactly one."""
    named = [c for c in (countries or []) if isinstance(c, str) and c.strip()]
    return named[0].strip() if len(named) == 1 else None


def identity_secret() -> str | None:
    return os.environ.get("PIPELINE_IDENTITY_SECRET") or None


def extract(conn: psycopg.Connection, project_codes: list[str] | None = None) -> ExtractReport:
    """Every indicator's outcomes, with trends, in one DataFrame (nothing written)."""
    report = ExtractReport()
    indicators: dict[tuple, list[dict]] = defaultdict(list)
    for pk in db.project_kpis(conn, project_codes):
        indicators[tuple(pk[k] for k in GROUP_KEYS)].append(pk)

    frames = []
    for key, pks in indicators.items():
        label = f"{pks[0]['project_code']}/{pks[0]['kpi_code']}"
        try:
            computed = _indicator(conn, pks, label, report)
        except Exception as e:  # one indicator's failure must not stop the others
            log.error("%s: extraction failed, its earlier outcomes are kept: %s", label, e)
            report.failed[label] = str(e)
            continue
        if computed is None:
            continue
        outcomes, mapped = computed
        outcomes = add_trends(outcomes, db.targets_baselines(conn, *key))
        frames.append(outcomes.assign(kpi_id=key[0], program_id=key[1], project_id=key[2],
                                      project_code=pks[0]["project_code"], kpi_code=pks[0]["kpi_code"]))
        if mapped:
            report.computed.append(key)
            if pks[0]["mapping"]["measure"]["type"] in ("count", "distinct_count", "sum"):
                report.counting.add(key)
    if frames:
        report.outcomes = _drop_duplicate_cells(pd.concat(frames, ignore_index=True))
    return report


def _indicator(conn: psycopg.Connection, pks: list[dict], label: str,
               report: ExtractReport) -> tuple[pd.DataFrame, bool] | None:
    """(outcomes with dataset_id, computed by the mapping engine), or None without a dump yet."""
    dumps = []
    for pk in pks:
        dump = db.latest_data_log(conn, pk["project_id"], pk["asset_uid"])
        if dump is None:
            log.warning("%s: no dump of asset %s yet, run `dump` first", label, pk["asset_uid"])
            return None
        dumps.append(dump)

    mapped = [pk for pk in pks if pk.get("mapping")]
    if mapped:
        if len(mapped) != len(pks):
            raise mapping.MappingError("some of the indicator's sources have a mapping and some don't: "
                                       "give all of them a mapping")
        sources = [engine.Source(mapping.parse(pk["mapping"]), dump["data"], dump["id"], pk["id"],
                                 only_country(pk.get("project_countries")))
                   for pk, dump in zip(pks, dumps)]
        mapping.check_latest(sources[0].mapping, pks[0]["aggregation_method"])
        outcomes, run = engine.run(sources, identity_secret())
        report.runs[label] = run
        log.info("%s: %s", label, run.summary())
        for warning in run.warnings:
            log.warning("%s: %s", label, warning)
        # a row's dataset: the dump holding the first record it was computed from
        outcomes["dataset_id"] = [next((u["d"] for u in units if u["d"]), str(dumps[0]["id"]))
                                  for units in outcomes["lineage"]]
        for column in ("value", "numerator", "denominator"):
            outcomes[column] = [None if v is None or pd.isna(v) else to_decimal(float(v)) for v in outcomes[column]]
        return outcomes, True

    parts = []
    for pk, dump in zip(pks, dumps):
        src = KpiSource.from_project_kpi(pk)
        outcomes = aggregate(build_frame(dump["data"], src), src)
        outcomes["value"] = outcomes["value"].map(to_decimal)
        log.info("%s: %d outcomes from %s", label, len(outcomes), dump["id"])
        parts.append(outcomes.assign(dataset_id=dump["id"]))
    return pd.concat(parts, ignore_index=True), False


def write(conn: psycopg.Connection, report: ExtractReport) -> ExtractReport:
    """Replace earlier unverified pipeline outcomes with the new ones, all in one transaction.

    Cells with a verified, flagged or manual outcome are skipped; when the data now disagrees with a
    reviewed one, the new value is noted on it (pending_value). A rejected cell stays away while the
    data still gives the rejected value."""
    groups: dict[tuple, pd.DataFrame] = {}
    if not report.outcomes.empty:
        for key, group in report.outcomes.groupby(list(GROUP_KEYS), sort=False):
            groups[tuple(key)] = group
    for key in report.computed:
        groups.setdefault(tuple(key), None)
    if not groups:
        return report
    with conn.transaction():
        for key, group in groups.items():
            report.replaced += db.delete_pipeline_unverified(conn, *key)
            existing = db.live_outcomes(conn, *key)
            rejected = db.rejected_cells(conn, *key)
            rows = [] if group is None else [_db_row(r) for r in group.to_dict("records")]
            fresh = []
            for row in rows:
                cell = db.cell_key(row)
                if cell in existing:
                    report.skipped_existing += 1
                elif cell in rejected and _same(rejected[cell], row["value"]):
                    report.skipped_rejected += 1
                else:
                    fresh.append(row)
            report.written += db.insert_outcomes(conn, fresh)
            _note_changes(conn, report, existing, {db.cell_key(r): r["value"] for r in rows},
                          tuple(key) in report.counting)
    return report


def _note_changes(conn: psycopg.Connection, report: ExtractReport, existing: dict[tuple, dict],
                  computed: dict[tuple, Decimal], counting: bool) -> None:
    for cell, outcome in existing.items():
        if outcome["dataset_id"] is None or outcome["status"] == "UNVERIFIED":
            continue  # entered by hand: nothing to compare with
        if cell in computed:
            new = computed[cell]
        elif counting and not cell[-1]:
            new = Decimal(0)  # the total's cell no longer has any record
        else:
            continue
        pending = None if _same(outcome["value"], new) else new
        if pending is not None:
            report.changed_reviewed += 1
        if not _same(outcome["pending_value"], pending):
            db.set_pending_value(conn, outcome["id"], pending)


def _same(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return abs(Decimal(str(a)) - Decimal(str(b))) < Decimal("0.00005")


def _drop_duplicate_cells(outcomes: pd.DataFrame) -> pd.DataFrame:
    """Two block (unmapped) ProjectKpis of one indicator would produce the same cells."""
    keys = outcomes.apply(lambda r: (r["kpi_id"], r["program_id"], r["project_id"], db.cell_key(r)), axis=1)
    duplicated = keys.duplicated()
    if duplicated.any():
        log.warning("%d outcome rows dropped: another ProjectKpi of the same project/program/KPI already "
                    "produced the same period, admin area and disaggregate (give them mappings to combine them)",
                    int(duplicated.sum()))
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
        "numerator": clean(r.get("numerator")), "denominator": clean(r.get("denominator")),
        "lineage": r["lineage"] if isinstance(r.get("lineage"), list) else None,
        "progress": clean(r["progress"]), "variance": clean(r["variance"]), "on_track": clean(r["on_track"]),
    }

"""`python -m kobo_pipeline preview`: run mapped indicators without writing, with the same engine as
the nightly run. Prints counts of what happened to the records and the aggregated rows only."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from kobo_pipeline import db, engine, mapping
from kobo_pipeline.outcomes import only_country

SHOWN = ("period_year", "period_quarter", "period_month", "admin0_en", "region", "admin1_en", "disaggregate",
         "value", "numerator", "denominator")


def _show(label: str, sources: list[engine.Source]) -> None:
    frame, report = engine.run(sources)
    print(f"\n== {label}\n{report.summary()}")
    for dimension, count in report.unmapped_values.items():
        print(f"  {dimension}: {count} answers outside its values or bands")
    for warning in report.warnings:
        print(f"  warning: {warning}")
    shown = frame[[c for c in SHOWN if not frame[c].isna().all()]] if len(frame) else frame[list(SHOWN)]
    print(shown.to_string(index=False, max_rows=60) if len(frame) else "no rows")


def offline(mapping_file: str, submissions_file: str) -> int:
    try:
        spec = mapping.parse(json.loads(Path(mapping_file).read_text()))
        submissions = json.loads(Path(submissions_file).read_text())
        _show(Path(mapping_file).name, [engine.Source(spec, submissions)])
    except (mapping.MappingError, OSError, json.JSONDecodeError) as e:
        print(f"preview failed: {e}")
        return 1
    return 0


def from_database(conn, project_codes: list[str] | None, kpi_code: str | None) -> int:
    indicators: dict[tuple, list[dict]] = defaultdict(list)
    for pk in db.project_kpis(conn, project_codes):
        if pk.get("mapping") and (not kpi_code or pk["kpi_code"] == kpi_code):
            indicators[(pk["project_code"], pk["program_code"], pk["kpi_code"])].append(pk)
    if not indicators:
        print("no mapped indicator matches")
        return 1
    failed = 0
    for (project, program, kpi), pks in indicators.items():
        label = f"{project} / {program} / {kpi}"
        try:
            sources = []
            for pk in pks:
                dump = db.latest_data_log(conn, pk["project_id"], pk["asset_uid"])
                if dump is None:
                    raise mapping.MappingError(f"no dump of asset {pk['asset_uid']} yet")
                sources.append(engine.Source(mapping.parse(pk["mapping"]), dump["data"], dump["id"], pk["id"],
                                             only_country(pk.get("project_countries"))))
            _show(label, sources)
        except mapping.MappingError as e:
            print(f"\n== {label}\nfailed: {e}")
            failed += 1
    return 1 if failed else 0

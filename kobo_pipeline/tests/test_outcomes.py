"""The cells outcomes are matched by (the database side is covered by an end-to-end run)."""
import pandas as pd

from kobo_pipeline import db
from kobo_pipeline.engine import Source, run
from kobo_pipeline.mapping import parse
from kobo_pipeline.outcomes import _db_row, _drop_duplicate_cells


def test_cell_keys_treat_every_kind_of_missing_month_alike():
    row = {"period_year": 2026, "period_quarter": "Q1", "disaggregate": {}}
    keys = {db.cell_key({**row, "period_month": month}) for month in (None, float("nan"), pd.NA)}
    assert len(keys) == 1


def test_engine_rows_pass_through_the_writer_preparation():
    doc = {"schemaVersion": 2, "unit": {"level": "submission"}, "measure": {"type": "count"}}
    frame, _ = run([Source(parse(doc), [{"_id": 1, "_submission_time": "2026-01-02T00:00:00"}], "d", "k")])
    frame = frame.assign(kpi_id="k", program_id="p", project_id="j", dataset_id="d",
                         progress=None, variance=None, on_track=None)
    rows = [_db_row(r) for r in _drop_duplicate_cells(frame).to_dict("records")]
    assert rows[0]["period_month"] is None and rows[0]["lineage"][0]["s"] == "1"

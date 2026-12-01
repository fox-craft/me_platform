"""What writing does with cells reviewers have decided on (database calls replaced; the SQL itself is
covered by the end-to-end run)."""
from contextlib import nullcontext
from decimal import Decimal

import pandas as pd
import pytest

from kobo_pipeline import db
from kobo_pipeline.outcomes import ExtractReport, write

KEY = ("kpi", "program", "project")
CELL = {"period_year": 2026, "period_quarter": "Q1", "period_month": None, "admin0_en": None, "region": None,
        "admin1_en": None, "disaggregate": {}}


class Conn:
    def transaction(self):
        return nullcontext()


@pytest.fixture
def stored(monkeypatch):
    state = {"existing": {}, "rejected": {}, "inserted": [], "pending": {}}
    monkeypatch.setattr(db, "delete_pipeline_unverified", lambda *a: 0)
    monkeypatch.setattr(db, "live_outcomes", lambda *a: state["existing"])
    monkeypatch.setattr(db, "rejected_cells", lambda *a: state["rejected"])
    monkeypatch.setattr(db, "insert_outcomes", lambda c, rows: state["inserted"].extend(rows) or len(rows))
    monkeypatch.setattr(db, "set_pending_value", lambda c, i, v: state["pending"].__setitem__(i, v))
    return state


def report(value, counting=True):
    rows = [] if value is None else [{**CELL, "kpi_id": KEY[0], "program_id": KEY[1], "project_id": KEY[2],
                                      "value": Decimal(value), "dataset_id": "d", "progress": None,
                                      "variance": None, "on_track": None}]
    return ExtractReport(outcomes=pd.DataFrame(rows), computed=[KEY], counting={KEY} if counting else set())


def reviewed(value, pending=None):
    return {db.cell_key(CELL): {"id": "o1", "status": "VERIFIED", "dataset_id": "d", "value": Decimal(value),
                                "pending_value": pending}}


def test_a_reviewed_value_is_kept_and_the_difference_noted(stored):
    stored["existing"] = reviewed("2")
    result = write(Conn(), report("3"))
    assert stored["inserted"] == [] and stored["pending"] == {"o1": Decimal("3")}
    assert result.skipped_existing == 1 and result.changed_reviewed == 1


def test_the_note_goes_when_the_data_agrees_again(stored):
    stored["existing"] = reviewed("2", pending=Decimal("3"))
    write(Conn(), report("2"))
    assert stored["pending"] == {"o1": None}


def test_a_count_with_no_records_left_is_noted_as_zero_but_a_percentage_is_not(stored):
    stored["existing"] = reviewed("100")
    write(Conn(), report(None, counting=False))
    assert stored["pending"] == {}
    write(Conn(), report(None, counting=True))
    assert stored["pending"] == {"o1": Decimal(0)}


def test_a_rejected_value_stays_out_until_it_changes(stored):
    stored["rejected"] = {db.cell_key(CELL): Decimal("2.0000")}
    assert write(Conn(), report("2")).skipped_rejected == 1 and stored["inserted"] == []
    write(Conn(), report("3"))
    assert [r["value"] for r in stored["inserted"]] == [Decimal("3")]

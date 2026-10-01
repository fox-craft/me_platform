from contextlib import nullcontext
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from kobo_pipeline import db
from kobo_pipeline.outcomes import extract, write


@pytest.fixture
def setup(monkeypatch):
    pk = {
        "kpi_id": uuid4(), "program_id": uuid4(), "project_id": uuid4(),
        "project_code": "PROJECT", "kpi_code": "KPI", "asset_uid": "asset",
        "block_key": "kpi", "value_question": None, "aggregation_method": "COUNT",
        "disaggregator_config": {"filterMappings": {"consent": "yes"}}, "data_source_config": {},
    }
    dump = {"id": uuid4(), "data": []}
    old = {
        **{key: pk[key] for key in ("kpi_id", "program_id", "project_id")},
        "period_year": 2025, "period_quarter": "Q1", "period_month": None,
        "admin0_en": None, "region": None, "admin1_en": None, "disaggregate": {},
        "dataset_id": uuid4(), "status": "UNVERIFIED", "value": Decimal("5"),
    }
    stored = [old]
    monkeypatch.setattr(db, "project_kpis", lambda *args: [pk])
    monkeypatch.setattr(db, "latest_data_log", lambda *args: dump)
    monkeypatch.setattr(db, "targets_baselines", lambda *args: [])

    def matching(row, ids):
        return tuple(row[key] for key in ("kpi_id", "program_id", "project_id")) == ids

    def delete(conn, *ids):
        previous = len(stored)
        stored[:] = [r for r in stored if not (
            matching(r, ids) and r["status"] == "UNVERIFIED" and r["dataset_id"] is not None)]
        return previous - len(stored)

    def existing(conn, *ids):
        return {db.cell_key(r) for r in stored if matching(r, ids)}

    def insert(conn, rows):
        stored.extend({**r, "status": "UNVERIFIED"} for r in rows)
        return len(rows)

    monkeypatch.setattr(db, "delete_pipeline_unverified", delete)
    monkeypatch.setattr(db, "existing_cells", existing)
    monkeypatch.setattr(db, "insert_outcomes", insert)
    return SimpleNamespace(pk=pk, dump=dump, old=old, stored=stored,
                           conn=SimpleNamespace(transaction=nullcontext))


@pytest.mark.parametrize("submissions", [[], [
    {"_uuid": "u1", "_submission_time": "2025-01-01", "kpi/answered": "yes", "consent": "no"},
]])
def test_empty_or_fully_filtered_dump_clears_old_unverified_outcomes(setup, submissions):
    setup.dump["data"] = submissions
    report = write(setup.conn, extract(setup.conn))
    assert not report.failed
    assert report.replaced == 1
    assert report.written == 0
    assert setup.stored == []


@pytest.mark.parametrize("protected", ["verified", "manual"])
def test_empty_results_preserve_verified_and_manual_outcomes(setup, protected):
    if protected == "verified":
        setup.old["status"] = "VERIFIED"
    else:
        setup.old["dataset_id"] = None
    report = write(setup.conn, extract(setup.conn))
    assert not report.failed
    assert report.replaced == 0
    assert setup.stored == [setup.old]


def test_failed_extraction_preserves_previous_output(setup):
    setup.pk["aggregation_method"] = "INVALID"
    report = write(setup.conn, extract(setup.conn))
    assert "PROJECT/KPI" in report.failed
    assert report.replaced == 0
    assert setup.stored == [setup.old]


def test_missing_dump_preserves_previous_output(setup, monkeypatch):
    monkeypatch.setattr(db, "latest_data_log", lambda *args: None)
    report = write(setup.conn, extract(setup.conn))
    assert report.replaced == 0
    assert setup.stored == [setup.old]


def test_nonempty_results_replace_output_and_skip_a_protected_cell(setup):
    setup.old["status"] = "VERIFIED"
    setup.dump["data"] = [
        {"_uuid": "u1", "_submission_time": "2025-01-01", "kpi/answered": "yes", "consent": "yes"},
        {"_uuid": "u2", "_submission_time": "2025-04-01", "kpi/answered": "yes", "consent": "yes"},
    ]
    report = write(setup.conn, extract(setup.conn))
    assert not report.failed
    assert report.skipped_existing == 1
    assert report.written == 1
    assert len(setup.stored) == 2
    assert setup.stored[1]["period_quarter"] == "Q2"


def test_empty_group_is_replaced_when_another_group_has_results(setup, monkeypatch):
    other = {**setup.pk, "kpi_id": uuid4(), "kpi_code": "OTHER", "asset_uid": "other"}
    monkeypatch.setattr(db, "project_kpis", lambda *args: [setup.pk, other])
    monkeypatch.setattr(db, "latest_data_log", lambda conn, project, asset: setup.dump if asset == "asset" else {
        "id": uuid4(), "data": [
            {"_uuid": "u1", "_submission_time": "2025-01-01", "kpi/answered": "yes", "consent": "yes"},
        ],
    })
    report = write(setup.conn, extract(setup.conn))
    assert not report.failed
    assert report.replaced == 1
    assert report.written == 1
    assert all(row["kpi_id"] == other["kpi_id"] for row in setup.stored)


def test_one_failed_source_preserves_the_entire_group(setup, monkeypatch):
    failing = {**setup.pk, "aggregation_method": "INVALID"}
    monkeypatch.setattr(db, "project_kpis", lambda *args: [setup.pk, failing])
    setup.dump["data"] = [
        {"_uuid": "u1", "_submission_time": "2025-01-01", "kpi/answered": "yes", "consent": "yes"},
    ]
    report = write(setup.conn, extract(setup.conn))
    assert report.failed
    assert report.replaced == 0
    assert report.written == 0
    assert setup.stored == [setup.old]

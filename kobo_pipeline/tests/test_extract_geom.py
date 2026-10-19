from datetime import datetime, timezone
from uuid import uuid4

from kobo_pipeline.extract import KpiSource
from kobo_pipeline.extract_geom import (AssetConfig, admin_areas, explode, parse_geopoint, parse_time,
                                        submission_point, submission_row)

KPI_A, KPI_B = uuid4(), uuid4()


def pk(kpi_id, block, admin=None, filters=None, labels=None, code="K"):
    return {"kpi_id": kpi_id, "kpi_code": code, "project_code": "P", "block_key": block, "value_question": "v",
            "aggregation_method": "SUM", "data_source_config": {"choiceLabels": labels or {}},
            "disaggregator_config": {"adminMappings": admin or {}, "filterMappings": filters or {}}}


def sub(i, **extra):
    return {"_id": i, "_uuid": f"u{i}", "_submission_time": "2025-03-04T10:00:00", **extra}


def test_parse_geopoint_accepts_kobo_answers_and_rejects_no_fix():
    assert parse_geopoint("6.5 3.4 120.0 5.0") == (6.5, 3.4)
    assert parse_geopoint([6.5, 3.4]) == (6.5, 3.4)
    assert parse_geopoint("0 0 0 0") is None
    assert parse_geopoint("95 3") is None
    assert parse_geopoint("abc def") is None
    assert parse_geopoint(None) is None


def test_point_prefers_question_then_block_then_geolocation():
    s = sub(1, **{"location/loc_gps": "1 2 0 0", "other/gps": "3 4", "_geolocation": [5, 6]})
    assert submission_point(s, "location", "other/gps") == (3, 4)
    assert submission_point(s, "location", None) == (1, 2)
    assert submission_point(sub(2, _geolocation=[5, 6]), "location", None) == (5, 6)
    assert submission_point(sub(3), "location", None) is None


def test_time_is_utc():
    assert parse_time("2025-03-04T10:00:00") == datetime(2025, 3, 4, 10, tzinfo=timezone.utc)
    assert parse_time("2025-03-04T10:00:00Z") == datetime(2025, 3, 4, 10, tzinfo=timezone.utc)
    assert parse_time("nope") is None and parse_time(None) is None


def test_admin_areas_use_mappings_labels_and_fall_back_to_adm_questions():
    cfg = AssetConfig.from_project_kpis([pk(KPI_A, "kpi", admin={"admin0_en": "country", "region": "reg"},
                                            labels={"country": {"NGA": "Nigeria"}})])
    s = sub(1, **{"adm/country": "NGA", "adm/reg": "West Africa", "adm/adm_adm1": "Oyo", "adm/adm_adm2": "Ibadan"})
    assert admin_areas(s, cfg) == {"admin0_en": "Nigeria", "region": "West Africa",
                                   "admin1_en": "Oyo", "admin2_en": "Ibadan"}
    assert admin_areas(sub(2), cfg) == {"admin0_en": None, "region": None, "admin1_en": None, "admin2_en": None}


def test_kpi_comes_from_the_kpi_question_by_code_or_id():
    cfg = AssetConfig.from_project_kpis([pk(KPI_A, "a", code="A"), pk(KPI_B, "b", code="B")])
    row = submission_row(0, sub(1, **{"adm/adm_kpi": "b", "a/v": 1, "b/v": 2}), cfg, "location", None)
    assert row["kpi_id"] == KPI_B
    assert submission_row(0, sub(2, kpi=str(KPI_A)), cfg, "location", None)["kpi_id"] == KPI_A
    configured = AssetConfig.from_project_kpis([{**pk(KPI_A, "a", code="A"), "data_source_config": {"kpiQuestion": "which"}},
                                                pk(KPI_B, "b", code="B")])
    assert submission_row(0, sub(3, **{"x/which": "A"}), configured, "location", None)["kpi_id"] == KPI_A


def test_without_a_kpi_answer_the_single_block_answered_decides():
    cfg = AssetConfig.from_project_kpis([pk(KPI_A, "a", filters={"consent": "yes"}, code="A"), pk(KPI_B, "b", code="B")])
    assert submission_row(0, sub(1, **{"a/v": 1, "a/consent": "yes"}), cfg, "location", None)["kpi_id"] == KPI_A
    assert submission_row(0, sub(2, **{"a/v": 1, "a/consent": "no"}), cfg, "location", None)["kpi_id"] is None
    assert submission_row(0, sub(3, **{"a/v": 1, "a/consent": "yes", "b/v": 2}), cfg, "location", None)["kpi_id"] is None
    assert submission_row(0, sub(4, kpi="unknown"), cfg, "location", None)["kpi_id"] is None


def test_misconfigured_kpi_does_not_stop_the_points():
    bad = {**pk(KPI_A, "a"), "value_question": None}  # SUM needs a value question
    cfg = AssetConfig.from_project_kpis([bad, pk(KPI_B, "b")])
    assert [k for k, _, _ in cfg.kpis] == [KPI_B]


def test_explode_keeps_order_index_and_skips_unidentifiable_and_repeated_ids():
    cfg = AssetConfig()
    data = [sub(1, **{"location/loc_gps": "1 2"}), {"x": 1}, sub(1), sub(2)]
    rows, skipped = explode(data, cfg)
    assert [(r["submission_id"], r["submission_index"]) for r in rows] == [("1", 0), ("2", 3)]
    assert skipped == 1
    assert (rows[0]["lat"], rows[0]["lon"]) == (1, 2)
    assert rows[1]["lat"] is None and rows[1]["submission_uuid"] == "u2"


def test_id_falls_back_to_uuid():
    rows, _ = explode([{"_uuid": "abc"}], AssetConfig())
    assert rows[0]["submission_id"] == "abc"

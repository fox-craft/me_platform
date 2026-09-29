from decimal import Decimal

import pandas as pd

from kobo_pipeline.trends import add_trends, trend


def tb(type_, value, year, quarter=None, **cell):
    return {"type": type_, "value": Decimal(value), "period_year": year, "period_quarter": quarter,
            "period_month": None, "admin0_en": cell.get("admin0_en"), "region": None, "admin1_en": None,
            "disaggregate": cell.get("disaggregate", {})}


def outcome(value, year=2025, quarter="Q1", **cell):
    return {"period_year": year, "period_quarter": quarter, "period_month": None,
            "admin0_en": cell.get("admin0_en"), "region": None, "admin1_en": None,
            "disaggregate": cell.get("disaggregate", {}), "value": Decimal(value)}


def test_matches_backend_trend_calculator():
    # same numbers the backend's /v2/outcomes returned: progress 50.0, variance -25.0, onTrack false
    assert trend(Decimal(150), Decimal(200), Decimal(100)) == {"progress": 50.0, "variance": -25.0, "on_track": False}
    assert trend(Decimal(1), Decimal(3), Decimal(0)) == {"progress": 33.33, "variance": -66.67, "on_track": False}
    assert trend(Decimal(5), Decimal(5), Decimal(5))["progress"] is None
    assert trend(Decimal(5), Decimal(0), Decimal(1))["variance"] is None
    assert trend(Decimal(5), None, Decimal(1)) == {"progress": None, "variance": None, "on_track": None}


def test_target_exact_period_and_latest_baseline_up_to_year():
    tbs = [tb("BASELINE", 50, 2020, admin0_en="Nigeria"), tb("BASELINE", 100, 2022, admin0_en="Nigeria"),
           tb("BASELINE", 999, 2026, admin0_en="Nigeria"),  # after the outcome year: ignored
           tb("TARGET", 200, 2025, "Q1", admin0_en="Nigeria"), tb("TARGET", 400, 2025, "Q2", admin0_en="Nigeria")]
    out = add_trends(pd.DataFrame([outcome(150, admin0_en="Nigeria")]), tbs)
    assert (out.progress[0], out.variance[0], out.on_track[0]) == (50.0, -25.0, False)


def test_other_cells_do_not_match():
    tbs = [tb("BASELINE", 100, 2022, admin0_en="Ghana"), tb("TARGET", 200, 2025, "Q1", admin0_en="Ghana"),
           tb("BASELINE", 100, 2022, admin0_en="Nigeria", disaggregate={"sex": "female"}),
           tb("TARGET", 200, 2025, "Q1", admin0_en="Nigeria", disaggregate={"sex": "female"})]
    out = add_trends(pd.DataFrame([outcome(150, admin0_en="Nigeria"),
                                   outcome(250, admin0_en="Nigeria", disaggregate={"sex": "female"})]), tbs)
    assert pd.isna(out.progress[0]) and pd.isna(out.on_track[0])
    assert out.progress[1] == 150.0 and bool(out.on_track[1]) is True

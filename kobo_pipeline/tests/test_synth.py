import random
from datetime import date
from uuid import uuid4

from kobo_pipeline.extract import KpiSource, aggregate, build_frame, reports_kpi
from kobo_pipeline.extract_geom import AssetConfig, submission_row
from kobo_pipeline.synth import make_submissions, quarters, targets_and_baselines

PROJECT, PROGRAM = uuid4(), uuid4()
KPI_IDS = {"KPI 8": uuid4(), "KPI 7": uuid4(), "KPI 4a": uuid4()}


def pk(code, method, value_question="v", sex=False):
    block = code.lower().replace(" ", "_")
    return {"kpi_id": KPI_IDS[code], "kpi_code": code, "project_id": PROJECT, "project_code": "P", "program_id": PROGRAM,
            "block_key": block, "value_question": value_question, "aggregation_method": method,
            "asset_uid": "aX", "data_source_config": {"kpiQuestion": "kpi"},
            "disaggregator_config": {"disaggregatorMappings": {"sex": "rsp_sex"} if sex else {},
                                     "adminMappings": {"admin0_en": "adm0", "region": "adm_region", "admin1_en": "adm1"},
                                     "filterMappings": {"consent": "yes"}}}


PKS = [pk("KPI 8", "SUM", "kpi_8_value", sex=True), pk("KPI 7", "DISTINCT_COUNT", None, sex=True),
       pk("KPI 4a", "PERCENTAGE", "kpi_4a_value")]


def generate(seed=1):
    return make_submissions(PKS, ["Nigeria", "Uganda", "Atlantis"], (2024, 2025), date(2025, 6, 30), random.Random(seed))


def test_quarters_stop_at_the_quarter_of_until():
    assert quarters(2024, 2025, date(2025, 5, 1)) == [(2024, 1), (2024, 2), (2024, 3), (2024, 4), (2025, 1), (2025, 2)]


def test_every_submission_names_one_kpi_and_answers_only_its_block():
    subs = generate()
    assert subs and len({s["_id"] for s in subs}) == len(subs)
    assert {s["kpi"] for s in subs} == set(KPI_IDS)
    for s in subs:
        blocks = {k.split("/")[0] for k in s if k.startswith("kpi_")}
        assert blocks == {s["kpi"].lower().replace(" ", "_")}
        assert s["adm/adm0"] in ("Nigeria", "Uganda")  # unknown countries get nothing
        assert "2024-01-01" <= s["_submission_time"][:10] <= "2025-06-30"


def test_generation_is_deterministic_per_seed():
    assert generate(1) == generate(1)
    assert generate(1) != generate(2)


def test_each_source_reads_only_the_submissions_naming_its_kpi():
    subs = generate()
    for p in PKS:
        src = KpiSource.from_project_kpi(p)
        n = sum(s["kpi"] == p["kpi_code"] for s in subs)
        frame = build_frame(subs, src)
        assert 0 < len(frame) <= n  # consent "no" rows are filtered out
        assert all(reports_kpi(s, src) == (s["kpi"] == p["kpi_code"]) for s in subs)


def test_geom_rows_link_the_kpi_by_the_kpi_answer():
    subs = generate()
    cfg = AssetConfig.from_project_kpis(PKS)
    for i, s in enumerate(subs[:200]):
        row = submission_row(i, s, cfg, "location", None)
        assert row["kpi_id"] == KPI_IDS[s["kpi"]]
        assert row["admin0_en"] == s["adm/adm0"] and row["admin1_en"] == s["adm/adm1"] and row["admin2_en"] == s["adm/adm2"]


def test_targets_and_baselines_cover_the_total_cells_the_data_produces():
    subs = generate()
    p = PKS[0]
    rows = targets_and_baselines(p, subs, (2024, 2025), date(2025, 6, 30), random.Random(3))
    src = KpiSource.from_project_kpi(p)
    out = aggregate(build_frame(subs, src), src)
    totals = out[out["disaggregate"].map(lambda d: not d)]
    targets = [r for r in rows if r["type"] == "TARGET"]
    baselines = [r for r in rows if r["type"] == "BASELINE"]
    assert {(r["admin1_en"], r["period_year"], r["period_quarter"]) for r in targets} >= {
        (r.admin1_en, r.period_year, r.period_quarter) for r in totals.itertuples()}
    assert len(baselines) == totals.groupby(["admin0_en", "region", "admin1_en"]).ngroups
    assert {r["period_year"] for r in baselines} == {2023}
    assert all(r["value"] >= 1 for r in rows)  # SUM targets are whole numbers
    assert any((2025, "Q3") == (r["period_year"], r["period_quarter"]) for r in targets), "later quarters get targets too"

import pytest

from kobo_pipeline.extract import KpiSource, aggregate, build_frame


def sub(i, date, sex="female", country="NGA", value=None, consent="yes", **extra):
    s = {"_id": i, "_uuid": f"u{i}", "_submission_time": date, "adm/consent": consent,
         "adm/adm0": country, "kpi/rsp_sex": sex, **extra}
    if value is not None:
        s["kpi/val"] = value
    return s


def source(method, **kw):
    return KpiSource(block_key="kpi", method=method, value_question=None if method in ("COUNT", "DISTINCT_COUNT") else "val",
                     disaggregators={"sex": "rsp_sex"}, admin={"admin0_en": "adm0"}, filters={"consent": "yes"}, **kw)


SUBS = [
    sub(1, "2025-01-10T08:00:00", value=10),
    sub(2, "2025-02-11T08:00:00", sex="male", value=20),
    sub(3, "2025-02-12T08:00:00", value=30, consent="no"),   # filtered out
    sub(4, "2025-04-01T08:00:00", value=5),                   # Q2
    sub(5, "2025-01-15T08:00:00", country="GHA", value=7),
]


def rows(df):
    return {(r.period_quarter, r.admin0_en, tuple(r.disaggregate.items())): r.value for r in df.itertuples()}


def test_count_totals_and_breakdowns_per_period_and_admin():
    out = rows(aggregate(build_frame(SUBS, source("COUNT")), source("COUNT")))
    assert out[("Q1", "NGA", ())] == 2
    assert out[("Q1", "NGA", (("sex", "female"),))] == 1
    assert out[("Q1", "NGA", (("sex", "male"),))] == 1
    assert out[("Q2", "NGA", ())] == 1
    assert out[("Q1", "GHA", ())] == 1
    assert len(out) == 3 + 2 + 2  # Q1 NGA (total+2 sexes), Q2 NGA, Q1 GHA


def test_sum_and_average_and_latest():
    src = source("SUM")
    assert rows(aggregate(build_frame(SUBS, src), src))[("Q1", "NGA", ())] == 30
    src = source("AVERAGE")
    assert rows(aggregate(build_frame(SUBS, src), src))[("Q1", "NGA", ())] == 15
    src = source("LATEST")
    assert rows(aggregate(build_frame(SUBS, src), src))[("Q1", "NGA", ())] == 20


def test_distinct_count_dedups_on_key():
    subs = [sub(1, "2025-01-01", **{"kpi/rsp_key": "a"}), sub(2, "2025-01-02", **{"kpi/rsp_key": "a"}),
            sub(3, "2025-01-03", **{"kpi/rsp_key": "b"})]
    src = source("DISTINCT_COUNT", distinct_key="rsp_key")
    assert rows(aggregate(build_frame(subs, src), src))[("Q1", "NGA", ())] == 2


def test_percentage_weighted_average_and_ratio():
    subs = [sub(1, "2025-01-01", value="yes", w=1, d=4), sub(2, "2025-01-02", value="no", w=3, d=6),
            sub(3, "2025-01-03", value="Yes", w=0, d=0)]
    src = source("PERCENTAGE")
    assert rows(aggregate(build_frame(subs, src), src))[("Q1", "NGA", ())] == pytest.approx(200 / 3)

    subs = [sub(1, "2025-01-01", value=10, **{"kpi/w": 1, "kpi/d": 4}), sub(2, "2025-01-02", value=20, **{"kpi/w": 3, "kpi/d": 6})]
    src = source("WEIGHTED_AVERAGE", weight_question="w")
    assert rows(aggregate(build_frame(subs, src), src))[("Q1", "NGA", ())] == pytest.approx(17.5)
    src = source("RATIO", denominator_question="d")
    assert rows(aggregate(build_frame(subs, src), src))[("Q1", "NGA", ())] == pytest.approx(3.0)


def test_period_levels_and_choice_labels():
    src = source("COUNT", period_level="month", choice_labels={"adm0": {"NGA": "Nigeria"}})
    out = aggregate(build_frame(SUBS, src), src)
    jan = out[(out.period_month == 1) & (out.admin0_en == "Nigeria") & (out.disaggregate == {})]
    assert jan.iloc[0].value == 1 and jan.iloc[0].period_quarter == "Q1"
    src = source("COUNT", period_level="year")
    out = aggregate(build_frame(SUBS, src), src)
    assert set(out.period_quarter.dropna()) == set() and out.period_year.iloc[0] == 2025


def test_rows_without_a_date_are_dropped():
    subs = [sub(1, None), sub(2, "not a date"), sub(3, "2025-03-03")]
    src = source("COUNT")
    assert rows(aggregate(build_frame(subs, src), src))[("Q1", "NGA", ())] == 1


def test_empty_dump_gives_no_outcomes():
    src = source("SUM")
    assert aggregate(build_frame([], src), src).empty


def test_config_from_project_kpi_row():
    pk = {"block_key": "kpi_6", "aggregation_method": "SUM", "value_question": "q",
          "disaggregator_config": {"aggregateMethod": "COUNT", "disaggregatorMappings": {"sex": "rsp_sex"},
                                   "adminMappings": {"admin0_en": "adm0", "bogus": "x"}},
          "data_source_config": {"periodLevel": "month", "server": "https://x"}}
    src = KpiSource.from_project_kpi(pk)
    assert src.method == "COUNT" and src.admin == {"admin0_en": "adm0"} and src.period_level == "month"
    with pytest.raises(ValueError):
        KpiSource.from_project_kpi({**pk, "disaggregator_config": {}, "value_question": None})

"""The mapping engine, against hand-calculated results for a training-registration form."""
import copy

import pytest

from kobo_pipeline import engine, mapping, routing
from kobo_pipeline.engine import Source, clean_phone, run
from kobo_pipeline.mapping import MappingError, parse

P = "evt/evt_participants"


def person(pid=None, name=None, sex=None, age=None, phone=None, org=None):
    fields = {"rsp_program_id": pid, "rsp_name": name, "rsp_sex": sex, "rsp_age_band": age, "rsp_phone1": phone,
              "pro_org_name": org}
    return {f"{P}/{k}": v for k, v in fields.items() if v is not None}


def training(i, start, people, project="aid_i_moz", country="nga", adm1="Oyo", **extra):
    s = {"_id": i, "_uuid": f"u{i}", "_submission_time": "2026-12-01T10:00:00", "evt/evt_project": project,
         "evt/evt_start": start, "evt/evt_loc/evt_country": country, "evt/evt_loc/evt_adm1": adm1,
         "evt/evt_part/evt_attendance_n": "30", **extra}
    if people:
        s[P] = people
    return s


def spec(measure=None, **overrides):
    base = {
        "schemaVersion": 2,
        "unit": {"level": "repeat", "path": P},
        "measure": measure or {"type": "count"},
        "period": {"date": "evt/evt_start", "grain": "quarter"},
        "geography": {"country": "evt/evt_loc/evt_country", "admin1": "evt/evt_loc/evt_adm1"},
        "dimensions": [{"name": "sex", "field": f"{P}/rsp_sex"}],
    }
    base.update(overrides)
    return base


def distinct(scope="year", on_missing="exclude", identity=None):
    return {"type": "distinct_count", "scope": scope, "onMissing": on_missing,
            "identity": identity or [{"fields": [{"field": f"{P}/rsp_program_id", "clean": "id_or_phone"}]}]}


def values(frame, **disaggregate):
    """{(year, quarter): value} of the rows with exactly this disaggregate, summed over areas."""
    out = {}
    for row in frame.to_dict("records"):
        if row["disaggregate"] == disaggregate:
            key = (row["period_year"], row["period_quarter"])
            out[key] = out.get(key, 0) + row["value"]
    return out


def go(mapping_doc, *submissions, secret=None):
    return run([Source(parse(mapping_doc), list(submissions), "d1", "k1")], secret)


FEB_MAY = [
    training(1, "2026-02-10", [person("A-1", sex="female"), person("A-2", sex="male")]),
    training(2, "2026-05-12", [person("A-1", sex="female"), person("A-3", sex="female")]),
]


def test_count_counts_every_repeat_entry():
    frame, report = go(spec(), *FEB_MAY)
    assert values(frame) == {(2026, "Q1"): 2, (2026, "Q2"): 2}
    assert values(frame, sex="female") == {(2026, "Q1"): 1, (2026, "Q2"): 2}
    assert report.units == 4 and report.qualifying == 4


def test_distinct_per_year_counts_each_person_on_their_first_record():
    frame, report = go(spec(distinct("year")), *FEB_MAY)
    assert values(frame) == {(2026, "Q1"): 2, (2026, "Q2"): 1}      # the year adds up to 3 people
    assert values(frame, sex="female") == {(2026, "Q1"): 1, (2026, "Q2"): 1}
    assert report.duplicates == 1


@pytest.mark.parametrize("scope, expected", [
    ("quarter", {(2026, "Q1"): 2, (2026, "Q2"): 2}),
    ("submission", {(2026, "Q1"): 2, (2026, "Q2"): 2}),
    ("project", {(2026, "Q1"): 2, (2026, "Q2"): 1}),
])
def test_distinct_scopes(scope, expected):
    assert values(go(spec(distinct(scope)), *FEB_MAY)[0]) == expected


def test_year_and_project_scope_differ_across_years():
    later = training(3, "2027-01-05", [person("A-1", sex="female")])
    assert values(go(spec(distinct("year")), *FEB_MAY, later)[0])[(2027, "Q1")] == 1
    assert (2027, "Q1") not in values(go(spec(distinct("project")), *FEB_MAY, later)[0])


def test_a_late_record_moves_the_first_occurrence():
    late = training(9, "2026-01-03", [person("A-3", sex="female")])
    assert values(go(spec(distinct("year")), *FEB_MAY, late)[0]) == {(2026, "Q1"): 3}


def test_same_person_twice_in_one_submission():
    s = training(1, "2026-02-10", [person("A-1"), person("a 1".replace(" ", "-"))])
    assert values(go(spec(distinct("submission")), s)[0]) == {(2026, "Q1"): 1}


@pytest.mark.parametrize("written", ["0803 123 4567", "+234 803 123 4567", "00234-803-123-4567", "2348031234567",
                                     "8031234567"])
def test_phone_numbers_compare_by_country_and_national_number(written):
    assert clean_phone(written, "234") == "2348031234567"


def test_identity_falls_back_and_cleans_names_and_phones():
    identity = [{"fields": [{"field": f"{P}/rsp_program_id", "clean": "id_or_phone"}]},
                {"fields": [{"field": f"{P}/rsp_phone1", "clean": "phone"}, {"field": f"{P}/rsp_name", "clean": "text"}]}]
    frame, report = go(spec(distinct("year", identity=identity)),
                       training(1, "2026-02-10", [person(phone="08031234567", name="Amína  Bello")]),
                       training(2, "2026-02-20", [person(phone="+2348031234567", name="amina bello")]),
                       # a household phone with another name is another person
                       training(3, "2026-03-01", [person(phone="08031234567", name="Musa Bello")]))
    assert values(frame) == {(2026, "Q1"): 2}
    assert report.fallback_identity == 3


def test_a_phone_typed_as_participant_id_is_cleaned_like_a_phone():
    frame, _ = go(spec(distinct()), training(1, "2026-02-10", [person("0803 123 4567")]),
                  training(2, "2026-02-11", [person("+234 803 123 4567")]))
    assert values(frame) == {(2026, "Q1"): 1}


@pytest.mark.parametrize("on_missing, expected", [("exclude", 1), ("count_each", 3)])
def test_missing_identity_is_handled_as_configured_and_reported(on_missing, expected):
    s = training(1, "2026-02-10", [person("A-1"), person(name="x"), person(name="x")])
    frame, report = go(spec(distinct(on_missing=on_missing)), s)
    assert values(frame) == {(2026, "Q1"): expected}
    assert report.missing_identity == 2


def test_missing_identity_can_fail_the_indicator():
    with pytest.raises(MappingError, match="no identity"):
        go(spec(distinct(on_missing="fail")), training(1, "2026-02-10", [person(name="x")]))


def test_cross_tab_and_person_attributes_come_from_the_first_filled_answer():
    doc = spec(distinct(), dimensions=[{"name": "sex", "field": f"{P}/rsp_sex"},
                                       {"name": "age_band", "field": f"{P}/rsp_age_band", "values": {"1": "15-24"}}],
               combinations=[["sex"], ["age_band"], ["sex", "age_band"]])
    frame, report = go(doc, training(1, "2026-02-10", [person("A-1", age="1")]),
                       training(2, "2026-05-10", [person("A-1", sex="female")]),
                       training(3, "2026-06-10", [person("A-2", sex="male")]))
    assert values(frame, sex="female", age_band="15-24") == {(2026, "Q1"): 1}
    assert values(frame, sex="male", age_band="unknown") == {(2026, "Q2"): 1}
    assert sum(values(frame, sex="female").values()) + sum(values(frame, sex="male").values()) == 2
    assert report.attribute_conflicts == 0


def test_record_attribute_counts_a_person_once_per_value_but_once_in_the_total():
    doc = spec(distinct(), dimensions=[{"name": "topic", "field": "evt/evt_focus", "type": "record"}])
    frame, _ = go(doc, training(1, "2026-02-10", [person("A-1")], **{"evt/evt_focus": "practice"}),
                  training(2, "2026-02-11", [person("A-1")], **{"evt/evt_focus": "digital_tool"}))
    assert values(frame) == {(2026, "Q1"): 1}
    assert values(frame, topic="practice") == {(2026, "Q1"): 1}
    assert values(frame, topic="digital_tool") == {(2026, "Q1"): 1}


def test_multiple_choice_split_bands_and_omitted_blanks():
    doc = spec(dimensions=[
        {"name": "crop", "field": f"{P}/crops", "multiple": "split", "type": "record", "missing": "omit"},
        {"name": "age_group", "field": f"{P}/age", "bands": [{"min": 15, "max": 35, "label": "youth"},
                                                             {"min": 36, "max": 120, "label": "adult"}]}])
    frame, report = go(doc, training(1, "2026-02-10", [
        {f"{P}/crops": "maize cassava", f"{P}/age": "20"}, {f"{P}/age": "50"}, {f"{P}/age": "7"}]))
    assert values(frame, crop="maize") == {(2026, "Q1"): 1} and values(frame, crop="cassava") == {(2026, "Q1"): 1}
    assert values(frame, crop="unknown") == {}
    assert values(frame, age_group="youth") == {(2026, "Q1"): 1}
    assert values(frame, age_group="unknown") == {(2026, "Q1"): 1}
    assert report.unmapped_values == {"age_group": 1}


def test_geography_maps_codes_to_the_platforms_names_and_region():
    frame, report = go(spec(), training(1, "2026-02-10", [person("A-1")], country="cod"),
                       training(2, "2026-02-10", [person("A-2")], country="atlantis"))
    areas = set(zip(frame["admin0_en"], frame["region"].fillna("-")))
    assert areas == {("DR Congo", "Central Africa"), ("atlantis", "-")}
    assert report.unknown_countries == 1


def test_filters_on_parents_and_any_all_groups():
    doc = spec(filters={"all": [{"field": "evt/evt_project", "op": "eq", "value": "aid_i_moz"},
                                {"any": [{"field": f"{P}/rsp_sex", "op": "eq", "value": "female"},
                                         {"field": f"{P}/rsp_age_band", "op": "in", "value": ["1"]}]}]})
    frame, report = go(doc, training(1, "2026-02-10", [person(sex="female"), person(sex="male", age="1"),
                                                       person(sex="male", age="3")]),
                       training(2, "2026-02-10", [person(sex="female")], project="runres_ii"))
    assert values(frame) == {(2026, "Q1"): 2}
    assert report.filtered_out == 2


@pytest.mark.parametrize("op, value, expected", [("gt", "25", 1), ("gte", "25", 2), ("lt", "25", 1),
                                                 ("between", ["20", "25"], 2), ("ne", "25", 2), ("filled", None, 3)])
def test_numeric_operators(op, value, expected):
    doc = spec(filters={"all": [{"field": f"{P}/age", "op": op, "value": value}]}, dimensions=[])
    frame, _ = go(doc, training(1, "2026-02-10", [{f"{P}/age": a} for a in ("20", "25", "100")]))
    assert values(frame) == {(2026, "Q1"): expected}


def test_count_submissions_where_any_repeat_entry_matches():
    doc = spec(unit={"level": "submission"}, dimensions=[],
               filters={"all": [{"repeat": P, "where": {"all": [{"field": f"{P}/rsp_sex", "op": "eq",
                                                                  "value": "female"}]}}]})
    frame, _ = go(doc, *FEB_MAY, training(3, "2026-05-20", [person(sex="male")]))
    assert values(frame) == {(2026, "Q1"): 1, (2026, "Q2"): 1}


def test_whole_submission_sum_ignores_special_codes_and_is_not_multiplied_by_participants():
    doc = spec({"type": "sum", "field": "evt/evt_part/evt_attendance_n"}, unit={"level": "submission"}, dimensions=[])
    frame, _ = go(doc, *FEB_MAY, training(3, "2026-02-20", [], **{"evt/evt_part/evt_attendance_n": "-97"}))
    assert values(frame) == {(2026, "Q1"): 30, (2026, "Q2"): 30}


def test_summing_a_parent_value_per_repeat_entry_is_refused():
    with pytest.raises(MappingError, match="repeated for every entry"):
        parse(spec({"type": "sum", "field": "evt/evt_part/evt_attendance_n"}))


def test_a_field_of_another_repeat_is_refused():
    doc = spec(dimensions=[{"name": "tool", "field": "evt/tools/name"}])
    s = training(1, "2026-02-10", [person("A-1")], **{"evt/tools": [{"evt/tools/name": "x"}]})
    with pytest.raises(MappingError, match="not part of"):
        go(doc, s)


def test_distinct_partners_across_submissions_using_the_typed_name_for_other():
    doc = spec(distinct("year", identity=[{"fields": [{"field": "evt/evt_org/evt_partner_oth", "clean": "text"}]},
                                          {"fields": [{"field": "evt/evt_org/evt_partner", "clean": "code"}]}]),
               unit={"level": "submission"}, dimensions=[],
               filters={"all": [{"field": "evt/evt_org/evt_partner_type", "op": "ne", "value": "cgiar"}]})

    def event(i, partner, kind, other=None):
        extra = {"evt/evt_org/evt_partner": partner, "evt/evt_org/evt_partner_type": kind}
        if other:
            extra["evt/evt_org/evt_partner_oth"] = other
        return training(i, "2026-02-10", [], **extra)

    frame, _ = go(doc, event(1, "capad", "farmer_org"), event(2, "capad", "farmer_org"),
                  event(3, "other", "private", "Seed Co."), event(4, "other", "private", "seed co"),
                  event(5, "iita", "cgiar"))
    assert values(frame) == {(2026, "Q1"): 2}


def test_percentage_keeps_numerator_and_denominator():
    doc = spec({"type": "percentage", "field": f"{P}/rsp_sex", "positiveValues": ["female"]}, dimensions=[])
    frame, _ = go(doc, training(1, "2026-02-10", [person(sex="female")]),
                  training(2, "2026-02-11", [person(sex="male")] * 9 + [person(sex="female")], adm1="Kano"))
    cells = {r["admin1_en"]: (r["value"], r["numerator"], r["denominator"]) for r in frame.to_dict("records")}
    assert cells == {"Oyo": (100.0, 1.0, 1.0), "Kano": (10.0, 1.0, 10.0)}   # together 2/11, not 55%


@pytest.mark.parametrize("measure, value, numerator, denominator", [
    ({"type": "average", "field": "v"}, 15.0, 30.0, 2.0),
    ({"type": "weighted_average", "field": "v", "weightField": "w"}, 17.5, 70.0, 4.0),
    ({"type": "ratio", "field": "v", "denominatorField": "w"}, 7.5, 30.0, 4.0),
    ({"type": "latest", "field": "v"}, 20.0, None, None),
])
def test_other_measures(measure, value, numerator, denominator):
    doc = spec(measure, unit={"level": "submission"}, geography={}, dimensions=[])
    frame, _ = go(doc, training(1, "2026-02-10", [], v="10", w="1"), training(2, "2026-02-12", [], v="20", w="3"))
    row = frame.to_dict("records")[0]
    assert row["value"] == pytest.approx(value)
    assert (row["numerator"], row["denominator"]) == (numerator, denominator)


def test_sources_are_pooled_before_counting_even_with_different_question_paths():
    other = {"schemaVersion": 2, "unit": {"level": "repeat", "path": "people"},
             "measure": {"type": "distinct_count", "scope": "year", "onMissing": "exclude",
                         "identity": [{"fields": [{"field": "people/id", "clean": "id_or_phone"}]}]},
             "period": {"date": "when", "grain": "quarter"},
             "geography": {"country": "land", "admin1": "state"},
             "dimensions": [{"name": "sex", "field": "people/sex"}]}
    paper = [{"_id": 1, "when": "2026-01-04", "land": "NG", "state": "Oyo",
              "people": [{"people/id": "a-1", "people/sex": "female"}]}]
    frame, report = run([Source(parse(spec(distinct())), FEB_MAY, "d1", "k1"),
                         Source(parse(other), paper, "d2", "k2")])
    assert values(frame) == {(2026, "Q1"): 2, (2026, "Q2"): 1}    # A-1 counted once, from the earlier source
    assert report.duplicates == 2
    first = frame[(frame["period_quarter"] == "Q1") & (frame["disaggregate"] == {})]
    assert {u["d"] for units in first["lineage"] for u in units} == {"d1", "d2"}


def test_incompatible_sources_are_not_combined():
    with pytest.raises(MappingError, match="cannot be combined"):
        run([Source(parse(spec()), FEB_MAY), Source(parse(spec(distinct())), FEB_MAY)])


def test_lineage_hashes_identities_only_with_a_secret():
    without, _ = go(spec(distinct()), *FEB_MAY)
    assert {u["h"] for units in without["lineage"] for u in units} == {None}
    with_secret, _ = go(spec(distinct()), *FEB_MAY, secret="s3cret")
    hashes = {u["h"] for units in with_secret["lineage"] for u in units}
    assert len(hashes) == 3 and all(len(h) == 64 for h in hashes)
    assert "A-1" not in str(with_secret["lineage"].tolist()) and "a-1" not in str(with_secret["lineage"].tolist())


def test_report_holds_no_personal_data():
    _, report = go(spec(distinct()), training(1, "2026-02-10", [person("SECRET-ID", name="Private Name", sex="female")]))
    assert "SECRET" not in report.summary() and "Private" not in report.summary()


def test_a_renamed_question_fails_instead_of_publishing_nothing():
    with pytest.raises(MappingError, match="date question"):
        go(spec(period={"date": "evt/started_on", "grain": "quarter"}), *FEB_MAY)
    doc = spec({"type": "sum", "field": "evt/renamed"}, unit={"level": "submission"}, dimensions=[])
    with pytest.raises(MappingError, match="value question"):
        go(doc, *FEB_MAY)


def test_no_records_is_a_result_not_a_failure():
    doc = spec(filters={"all": [{"field": "evt/evt_project", "op": "eq", "value": "nobody"}]})
    frame, report = go(doc, *FEB_MAY)
    assert len(frame) == 0 and report.filtered_out == 4


def test_nested_repeats_see_their_parents():
    doc = spec(unit={"level": "repeat", "path": "day/person"}, geography={},
               period={"date": "day/date", "grain": "quarter"}, dimensions=[{"name": "sex", "field": "day/person/sex"}])
    s = {"_id": 1, "day": [{"day/date": "2026-02-01", "day/person": [{"day/person/sex": "female"}]},
                           {"day/date": "2026-05-01", "day/person": [{"day/person/sex": "male"}]}]}
    frame, _ = go(doc, s)
    assert values(frame) == {(2026, "Q1"): 1, (2026, "Q2"): 1}
    assert sorted(u["i"] for units in frame["lineage"] for u in units) == ["0.0", "0.0", "1.0", "1.0"]


def test_ambiguous_bare_names_are_refused():
    with pytest.raises(MappingError, match="ambiguous"):
        engine.Row({"a/name": 1, "b/name": 2}).get("name")


@pytest.mark.parametrize("change, message", [
    ({"schemaVersion": 1}, "schemaVersion"),
    ({"unit": {"level": "repeat"}}, "unit.path"),
    ({"measure": {"type": "distinct_count", "scope": "year"}}, "identity"),
    ({"measure": {"type": "distinct_count", "identity": [{"fields": [{"field": "x"}]}]}}, "scope"),
    ({"measure": {"type": "count", "field": "x"}}, "no value field"),
    ({"filters": {"all": [{"field": "x", "op": "like", "value": 1}]}}, "op"),
    ({"dimensions": [{"name": "Sex Group", "field": "x"}]}, "lower case"),
    ({"combinations": [["height"]]}, "defined dimensions"),
])
def test_invalid_mappings_are_refused(change, message):
    doc = copy.deepcopy(spec())
    doc.update(change)
    with pytest.raises(MappingError, match=message):
        mapping.parse(doc)


def test_routing_keeps_only_the_projects_submissions_and_reports_the_rest():
    shared = [training(1, "2026-02-10", [], project="aid_i_moz"), training(2, "2026-02-10", [], project="runres_ii"),
              training(3, "2026-02-10", [], project="someone_else")]
    rule = {"field": "evt/evt_project", "values": ["aid_i_moz"]}
    assert [s["_id"] for s in routing.route(shared, rule)] == [1]
    assert routing.route(shared, None) == shared
    assert routing.unmatched(shared, [rule, {"field": "evt/evt_project", "values": ["RUNRES_II"]}]) == 1
    assert routing.unmatched(shared, [rule, None]) is None
    with pytest.raises(routing.RoutingError, match="has the form changed"):
        routing.route(shared, {"field": "evt/renamed", "values": ["x"]})
    with pytest.raises(routing.RoutingError):
        routing.route(shared, {"field": "evt/evt_project"})


@pytest.mark.parametrize("scope, grain, allowed", [("year", "year", True), ("quarter", "quarter", True),
                                                   ("year", "quarter", False), ("project", "year", False),
                                                   ("submission", "quarter", False)])
def test_a_latest_value_kpi_needs_one_row_per_distinct_window(scope, grain, allowed):
    parsed = parse(spec(distinct(scope), period={"date": "evt/evt_start", "grain": grain}))
    mapping.check_latest(parsed, "SUM")
    if allowed:
        mapping.check_latest(parsed, "LATEST")
    else:
        with pytest.raises(MappingError, match="latest period only"):
            mapping.check_latest(parsed, "LATEST")


def test_the_map_handles_mapped_indicators():
    from uuid import uuid4

    from kobo_pipeline.extract_geom import AssetConfig, explode

    kpi = uuid4()
    cfg = AssetConfig.from_project_kpis([{
        "kpi_id": kpi, "kpi_code": "PR6", "project_code": "P", "mapping": spec(), "disaggregator_config": None,
        "data_source_config": {"choiceLabels": {}}}])
    rows, _ = explode(FEB_MAY, cfg)
    assert [(r["kpi_id"], r["admin0_en"], r["region"], r["admin1_en"]) for r in rows] == [
        (kpi, "Nigeria", "West Africa", "Oyo")] * 2


# ---- geography: the form's labels for codes, and a country for forms that don't ask it

def household(i, admin1="kaduna", **extra):
    return {"_id": i, "_submission_time": "2026-12-10T10:00:00", "adm/adm_adm1": admin1, **extra}


def where(**geography):
    return {"schemaVersion": 2, "unit": {"level": "submission"}, "measure": {"type": "count"},
            "geography": {"admin1": "adm/adm_adm1", **geography}}


def places(frame):
    return {(r["admin0_en"], r["region"], r["admin1_en"]): r["value"] for r in frame.to_dict("records")}


def test_codes_take_the_forms_labels_ignoring_case():
    frame, _ = run([Source(parse(where(labels={"admin1": {"kaduna": "Kaduna"}})), [household(1), household(2, "KADUNA")])])
    assert places(frame) == {(None, None, "Kaduna"): 2.0}


def test_a_form_with_no_country_question_uses_the_mapping_then_the_projects_country():
    mapped = parse(where(defaultCountry="Nigeria"))
    assert places(run([Source(mapped, [household(1)], default_country="Ghana")])[0]) == {
        ("Nigeria", "West Africa", "kaduna"): 1.0}                       # the mapping wins
    assert places(run([Source(parse(where()), [household(1)], default_country="Nigeria")])[0]) == {
        ("Nigeria", "West Africa", "kaduna"): 1.0}                       # else the project's only country
    assert places(run([Source(parse(where()), [household(1)])])[0]) == {(None, None, "kaduna"): 1.0}   # else none


def test_an_answered_country_beats_the_default_and_its_codes_are_labelled():
    doc = where(country="adm/country", defaultCountry="Nigeria", labels={"country": {"rw": "Rwanda"}})
    frame, _ = run([Source(parse(doc), [household(1, **{"adm/country": "rw"}), household(2)])])
    assert places(frame) == {("Rwanda", "Central Africa", "kaduna"): 1.0, ("Nigeria", "West Africa", "kaduna"): 1.0}


@pytest.mark.parametrize("labels, message", [
    ({"admin2": {"a": "b"}}, "not country, admin1 or region"),
    ({"admin1": ["kaduna"]}, "object of code: name"),
    ("kaduna", "is an object"),
])
def test_bad_geography_labels_are_refused(labels, message):
    with pytest.raises(MappingError, match=message):
        parse(where(labels=labels))


def test_the_project_country_is_taken_only_when_there_is_exactly_one():
    from kobo_pipeline.outcomes import only_country

    assert only_country(["Nigeria"]) == "Nigeria"
    assert only_country(["Nigeria", "Ghana"]) is None and only_country([]) is None and only_country(None) is None


def test_the_map_rows_get_the_same_labels_and_default_country():
    from uuid import uuid4

    from kobo_pipeline.extract_geom import AssetConfig, admin_areas

    cfg = AssetConfig.from_project_kpis([{
        "kpi_id": uuid4(), "kpi_code": "PR13", "project_code": "PJ-2", "disaggregator_config": None,
        "data_source_config": None, "project_countries": ["Nigeria"],
        "mapping": where(labels={"admin1": {"kaduna": "Kaduna"}})}])
    assert admin_areas(household(1), cfg) == {"admin0_en": "Nigeria", "region": "West Africa", "admin1_en": "Kaduna",
                                              "admin2_en": None}

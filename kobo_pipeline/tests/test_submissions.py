from kobo_pipeline.submissions import RowReader, block_rows


def test_plain_group_gives_one_row_when_answered():
    sub = {"_id": 1, "adm/adm0": "NGA", "kpi_6/trained": "yes"}
    assert block_rows(sub, "kpi_6") == [sub]


def test_skipped_group_gives_no_rows():
    assert block_rows({"_id": 1, "adm/adm0": "NGA"}, "kpi_6") == []


def test_repeat_block_gives_one_row_per_instance_with_parent_fields():
    sub = {"_id": 1, "adm/adm0": "NGA",
           "kpi_6/trainees": [{"kpi_6/trainees/sex": "female"}, {"kpi_6/trainees/sex": "male"}]}
    rows = block_rows(sub, "trainees")
    assert [r["kpi_6/trainees/sex"] for r in rows] == ["female", "male"]
    assert all(r["adm/adm0"] == "NGA" for r in rows)


def test_nested_repeat_inherits_every_ancestor():
    sub = {"_id": 1, "hh": [{"hh/head": "a", "hh/members": [{"hh/members/age": 3}, {"hh/members/age": 30}]}]}
    rows = block_rows(sub, "members")
    assert [r["hh/members/age"] for r in rows] == [3, 30]
    assert rows[0]["hh/head"] == "a" and rows[0]["_id"] == 1


def test_reader_prefers_the_block_then_any_group_then_full_path():
    row = {"other/rsp_sex": "male", "kpi_6/rsp_sex": "female", "adm/adm0": "NGA", "_uuid": "u1"}
    r = RowReader(row, "kpi_6")
    assert r.get("rsp_sex") == "female"
    assert r.get("adm0") == "NGA"
    assert r.get("other/rsp_sex") == "male"
    assert r.get("_uuid") == "u1"
    assert r.get("missing") is None and r.get(None) is None

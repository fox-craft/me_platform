from me_platform.ingest.kobo.repeats import count_repeats, iter_repeats


def test_nested_repeats_are_counted_at_every_depth():
    sub = {"_id": 1, "grp/q1": "x",
           "participants": [{"participants/name": "a", "sessions": [{"day": 1}, {"day": 2}]},
                            {"participants/name": "b", "sessions": []}]}
    rows = list(iter_repeats(sub))
    assert count_repeats(sub) == 4
    assert {r[0] for r in rows} == {"participants", "participants/sessions"}
    assert [r[2] for r in rows if r[0] == "participants"] == [0, 1]


def test_lists_of_scalars_are_not_repeats():
    assert count_repeats({"multi": ["a", "b"], "n": 3}) == 0

"""prune(): what is reported, and that a dry run deletes nothing (the SQL is covered by an end-to-end run)."""
from kobo_pipeline import db
from kobo_pipeline.prune import prune


def test_counts_are_totalled_and_a_dry_run_asks_for_no_delete(monkeypatch):
    asked = []
    rows = [{"project_code": "PJ-1", "asset_uid": "aA", "prunable": 2, "referenced": 1},
            {"project_code": "PJ-2", "asset_uid": "aB", "prunable": 0, "referenced": 3}]
    monkeypatch.setattr(db, "superseded_dumps", lambda conn, codes, delete: asked.append((codes, delete)) or rows)

    dry = prune(None, ["PJ-1"], dry_run=True)
    assert (dry.deleted, dry.referenced) == (2, 4)
    real = prune(None)
    assert real.deleted == 2 and asked == [(["PJ-1"], False), (None, True)]

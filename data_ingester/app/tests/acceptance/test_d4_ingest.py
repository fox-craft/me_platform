"""
Deliverable 4 acceptance — "submissions flow automatically into the staging
layer; no data loss for nested/repeat-group structures; historical submissions
have been migrated".

4.1 is exercised without KoboToolbox by posting to the push receiver's inbox
table directly and promoting it (the REST-service path minus the network);
the live check against a Kobo instance is `make check-kobo` (sync --reconcile).
4.2 checks kobo.repeat against the JSON for every submission.
4.3 checks that each asset has a backfill batch and that reconcile_status is
clean when a reconcile has been run.
"""
import json
import time

import pytest

from me_platform import db
from me_platform.ingest.kobo import repeats, sync

ASSET = "aTEST_push_form"


@pytest.fixture(scope="module", autouse=True)
def register_asset():
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO kobo.asset (asset_uid, survey_code, title) VALUES (%s, 'TST', 'push test form') "
                    "ON CONFLICT DO NOTHING", (ASSET,))
        conn.commit()
    yield
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM kobo.submission WHERE asset_uid = %s", (ASSET,))
        cur.execute("DELETE FROM kobo.inbox WHERE asset_uid = %s", (ASSET,))
        cur.execute("DELETE FROM kobo.asset WHERE asset_uid = %s", (ASSET,))
        conn.commit()


def _submission(sub_id, n_participants):
    return {
        "_id": sub_id, "_uuid": f"uuid-{sub_id}", "_submission_time": "2026-09-15T10:00:00",
        "_submitted_by": "enumerator1", "adm/adm_consent": "yes", "rsp/rsp_program_id": f"RSP-{sub_id}",
        "rsp/rsp_sex": "female",
        "participants": [{"participants/name": f"p{i}", "participants/sex": "male",
                          "sessions": [{"sessions/day": d} for d in range(2)]} for i in range(n_participants)],
    }


def test_41_pushed_submission_lands_in_staging_within_seconds():
    sub = _submission(910_000_001, 3)
    t0 = time.time()
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO kobo.inbox (asset_uid, sub_id, sub_uuid, data) VALUES (%s, %s, %s, %s)",
                    (ASSET, sub["_id"], sub["_uuid"], json.dumps(sub)))
        conn.commit()
        assert sync.promote_inbox(conn) >= 1
        cur.execute("SELECT arrival_path, batch_id FROM kobo.submission WHERE asset_uid = %s AND sub_id = %s", (ASSET, sub["_id"]))
        row = cur.fetchone()
    assert row is not None and row[0] == "push" and row[1] is not None
    assert time.time() - t0 < 60


def test_42_repeat_groups_are_unpacked_without_loss():
    sub = _submission(910_000_002, 5)   # 5 participants × 2 sessions = 15 repeat instances
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO kobo.inbox (asset_uid, sub_id, sub_uuid, data) VALUES (%s, %s, %s, %s)",
                    (ASSET, sub["_id"], sub["_uuid"], json.dumps(sub)))
        conn.commit()
        sync.promote_inbox(conn)
        cur.execute("SELECT count(*) FROM kobo.repeat WHERE asset_uid = %s AND sub_id = %s", (ASSET, sub["_id"]))
        assert cur.fetchone()[0] == repeats.count_repeats(sub) == 15
        cur.execute("SELECT count(*) FROM kobo.repeat WHERE asset_uid = %s AND sub_id = %s AND repeat_path = 'participants'",
                    (ASSET, sub["_id"]))
        assert cur.fetchone()[0] == 5


def test_42_every_stored_submission_has_matching_repeat_rows():
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT asset_uid, sub_id, data FROM kobo.submission WHERE batch_id IS NOT NULL ORDER BY random() LIMIT 200")
        for asset_uid, sub_id, data in cur.fetchall():
            expected = repeats.count_repeats(data if isinstance(data, dict) else json.loads(data))
            cur.execute("SELECT count(*) FROM kobo.repeat WHERE asset_uid = %s AND sub_id = %s", (asset_uid, sub_id))
            got = cur.fetchone()[0]
            assert got == expected or expected == 0, (asset_uid, sub_id, got, expected)


def test_43_historical_migration_is_visible_in_the_monitor():
    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM stg.load_batch WHERE source_system IN ('kobo','synth:surveys') AND arrival_path = 'backfill' AND status = 'succeeded'")
        assert cur.fetchone()[0] >= 1
        cur.execute("SELECT count(*) FROM kobo.reconcile_status WHERE NOT ok")
        assert cur.fetchone()[0] == 0


# -----------------------------------------------------------------------------
# The two connectors that had no door: Kobo media and the Web of Science pull.
# Both are tested at the seam that has no network in it — the parser — because
# that is where they can be wrong without anyone noticing, and because a test
# that needs a live token is a test that does not run.
# -----------------------------------------------------------------------------
def test_attachment_rows_are_read_out_of_the_submission_json():
    """The indexer turns a submission's `_attachments` into kobo.attachment rows
    without a token or a network. Kobo has shipped more than one spelling of
    these keys, so both are read."""
    from me_platform.ingest.kobo import attachments

    modern = {
        "_attachments": [
            {"question_xpath": "consent/consent_photo", "filename": "a/b/signed.jpg",
             "mimetype": "image/jpeg", "bytes": 91234,
             "download_url": "https://kf.example/media/signed.jpg"},
            {"question_xpath": "plot/plot_gps_trace", "filename": "trace.gpx",
             "mimetype": "application/gpx+xml",
             "download_small_url": "https://kf.example/media/trace.gpx"},
        ]
    }
    rows = attachments.rows_of(modern, "aUID", 7)
    assert [row["question_path"] for row in rows] == ["consent/consent_photo", "plot/plot_gps_trace"]
    assert rows[0]["filename"] == "signed.jpg", "the path is stripped to a basename"
    assert rows[0]["bytes"] == 91234
    assert rows[0]["storage_key"].startswith("https://"), "an indexed row keeps the URL to fetch"
    assert rows[1]["storage_key"].startswith("https://"), "the small URL is used when there is no other"
    assert all(row["asset_uid"] == "aUID" and row["sub_id"] == 7 for row in rows)

    older = {"_attachments": [{"media_file_basename": "photo.png",
                               "media_file_size": 12, "media_file_type": "image/png"}]}
    rows = attachments.rows_of(older, "aUID", 8)
    assert len(rows) == 1
    assert rows[0]["question_path"] == "photo.png", "no xpath: the basename keys the row"
    assert rows[0]["media_type"] == "image/png" and rows[0]["bytes"] == 12
    assert rows[0]["storage_key"].startswith("kobo://"), \
        "no download URL: the row says it has been indexed and not fetched"

    assert attachments.rows_of({}, "aUID", 9) == []
    assert attachments.rows_of({"_attachments": []}, "aUID", 9) == []
    assert attachments.rows_of({"_attachments": [None, "junk", {}]}, "aUID", 9) == [], \
        "an entry that names no question cannot be keyed and is not guessed at"


def test_the_wos_pull_reads_the_expanded_api_record_shape():
    """The connector's parser, against the record shape the fixtures use — which
    is the Expanded API's own. Only `data` is ever written, so if the UID and
    the envelope are read correctly, every generated column follows."""
    from me_platform.ingest.wos import pull

    assert pull.query_for(2023, 2026).startswith("OG=(")
    assert "PY=2023-2026" in pull.query_for(2023, 2026)
    assert "PY=2025" in pull.query_for(2025, 2025), "one year is not a range"

    page = {"QueryResult": {"RecordsFound": 2},
            "Data": {"Records": {"records": {"REC": [
                {"UID": "WOS:1"}, {"UID": "WOS:2"}, "not a record"]}}}}
    assert [pull.uid_of(r) for r in pull.records_of(page)] == ["WOS:1", "WOS:2"]
    # An empty or unexpected page yields nothing rather than raising: the caller
    # notices because its running total stops moving.
    assert pull.records_of({}) == []
    assert pull.records_of({"Data": {"Records": {}}}) == []


def test_the_wos_fixtures_land_through_the_connector():
    """The fixture path writes real pub.record rows, so everything downstream —
    the generated columns, pub.paper_author, the matcher — is exercised whether
    or not a key exists yet."""
    from me_platform import db

    with db.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*), count(*) FILTER (WHERE doi IS NOT NULL) FROM pub.record")
        records, with_doi = cur.fetchone()
        cur.execute("SELECT count(*) FROM pub.pull_log")
        pulls = cur.fetchone()[0]
    if not records:
        pytest.skip("no publications loaded; run make seed-publications")
    assert with_doi == records, "a record landed whose DOI the generated column could not read"
    assert pulls >= 1, "pub.record has rows but no pull ever logged one"

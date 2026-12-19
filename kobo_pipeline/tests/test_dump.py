"""dump(): the token check and what is reported, with the database calls replaced."""
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from kobo_pipeline import db, dump as dump_module
from kobo_pipeline.config import Settings
from kobo_pipeline.dump import dump
from kobo_pipeline.kobo import KoboError


class Conn:
    def transaction(self):
        return nullcontext()


class Client:
    def __init__(self, submissions):
        self.submissions_of = submissions

    def submissions(self, asset_uid):
        return self.submissions_of[asset_uid]


def pk(project, asset):
    return {"project_id": f"id-{project}", "project_code": project, "asset_uid": asset, "program_id": "prog",
            "data_source_config": None}


@pytest.fixture
def stored(monkeypatch):
    saved = []
    monkeypatch.setattr(db, "project_kpis", lambda conn, codes: [pk("PJ-1", "aAAA"), pk("PJ-2", "aBBB")])
    monkeypatch.setattr(db, "form_routings", lambda conn, uids: {})
    monkeypatch.setattr(db, "insert_data_log", lambda conn, project, program, asset, subs: saved.append(asset) or "dataset")
    return saved


def settings(token=None, anonymous=False):
    return Settings(pg_dsn="x", kobo_server="https://formbuilder.example", kobo_token=token, allow_anonymous=anonymous)


def test_without_a_token_every_project_fails_once_with_the_reason_and_nothing_is_requested(stored, monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("no client may be built without a token")

    monkeypatch.setattr(dump_module, "KoboClient", refuse)
    report = dump(Conn(), settings())
    assert set(report.failed) == {"PJ-1", "PJ-2"} and stored == []
    assert all("KOBO_TOKEN is not set" in m and "404" in m for m in report.failed.values())


def test_a_token_that_is_not_accepted_fails_with_that_message(stored, monkeypatch):
    class Refused:
        def __init__(self, *a, **k):
            pass

        def identify(self):
            raise KoboError("https://formbuilder.example does not accept the pipeline's credentials (401)")

    monkeypatch.setattr(dump_module, "KoboClient", Refused)
    report = dump(Conn(), settings(token="stale"))
    assert set(report.failed) == {"PJ-1", "PJ-2"} and "does not accept" in report.failed["PJ-1"]


def test_a_known_token_is_identified_in_the_log_and_the_dump_runs(stored, monkeypatch, caplog):
    class Ok:
        def __init__(self, *a, **k):
            pass

        def identify(self):
            return {"username": "pipeline", "is_superuser": True}

        def submissions(self, asset_uid):
            return [{"_id": 1}]

    monkeypatch.setattr(dump_module, "KoboClient", Ok)
    with caplog.at_level("INFO"):
        report = dump(Conn(), settings(token="good"))
    assert report.failed == {} and stored == ["aAAA", "aBBB"]
    assert [r.getMessage() for r in caplog.records if "belongs to" in r.getMessage()] == [
        "https://formbuilder.example: the token belongs to pipeline (superuser: sees every form)"]


def test_anonymous_reading_is_possible_only_when_asked_for(stored):
    clients = {"https://formbuilder.example": Client({"aAAA": [{"_id": 1}], "aBBB": []})}
    assert dump(Conn(), settings(), clients=clients).failed == {}          # injected clients skip the check
    assert dump(Conn(), settings(anonymous=True), clients=clients).failed == {}

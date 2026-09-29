import json

import pytest

from kobo_pipeline.kobo import AssetNotFound, KoboClient, KoboError


class FakeResponse:
    def __init__(self, status, payload=None):
        self.status_code, self.payload = status, payload or {}
        self.ok, self.text = status < 400, json.dumps(self.payload)

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, submissions, status=200):
        self.submissions, self.status, self.headers, self.calls = submissions, status, {}, []

    def get(self, url, params, timeout):
        self.calls.append(json.loads(params["query"]))
        if self.status != 200:
            return FakeResponse(self.status)
        after = json.loads(params["query"]).get("_id", {}).get("$gt", 0)
        page = [s for s in self.submissions if s["_id"] > after][: params["limit"]]
        return FakeResponse(200, {"results": page})


def test_pages_by_id_until_a_short_page():
    session = FakeSession([{"_id": i} for i in range(1, 6)])
    client = KoboClient("https://kf.example.org/", "tok", page_size=2, session=session)
    assert [s["_id"] for s in client.submissions("aAsset")] == [1, 2, 3, 4, 5]
    assert session.calls == [{}, {"_id": {"$gt": 2}}, {"_id": {"$gt": 4}}]
    assert session.headers["Authorization"] == "Token tok"


def test_errors():
    with pytest.raises(AssetNotFound):
        KoboClient("https://x", None, session=FakeSession([], 404)).submissions("a")
    with pytest.raises(KoboError, match="KOBO_TOKEN"):
        KoboClient("https://x", None, session=FakeSession([], 401)).submissions("a")

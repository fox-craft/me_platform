"""KoboToolbox REST API (v2) client: every submission of an asset."""
from __future__ import annotations

import json
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class KoboError(Exception):
    pass


class AssetNotFound(KoboError):
    """The asset uid does not exist on the server (or the token cannot see it)."""


class KoboClient:
    def __init__(self, server: str, token: str | None, page_size: int = 1000, timeout: int = 120,
                 session: requests.Session | None = None):
        self.server = server.rstrip("/")
        self.page_size = page_size
        self.timeout = timeout
        self.session = session or requests.Session()
        if session is None:
            retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504),
                          allowed_methods=("GET",))
            self.session.mount("https://", HTTPAdapter(max_retries=retry))
            self.session.mount("http://", HTTPAdapter(max_retries=retry))
        if token:
            self.session.headers["Authorization"] = f"Token {token}"

    def submissions(self, asset_uid: str) -> list[dict[str, Any]]:
        """All submissions, ascending by _id. Pages advance by _id rather than offset,
        so submissions arriving mid-download don't shift pages."""
        url = f"{self.server}/api/v2/assets/{asset_uid}/data.json"
        params: dict[str, Any] = {"sort": json.dumps({"_id": 1}), "limit": self.page_size}
        results: list[dict[str, Any]] = []
        last_id = None
        while True:
            params["query"] = json.dumps({} if last_id is None else {"_id": {"$gt": last_id}})
            page = self._get(url, params).get("results", [])
            results.extend(page)
            if len(page) < self.page_size:
                return results
            last_id = page[-1]["_id"]

    def _get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            resp = self.session.get(url, params=params, timeout=self.timeout)
        except requests.RequestException as e:
            raise KoboError(f"GET {url} failed: {e}") from e
        if resp.status_code == 404:
            raise AssetNotFound(url)
        if resp.status_code in (401, 403):
            raise KoboError(f"GET {url}: {resp.status_code} — check KOBO_TOKEN")
        if not resp.ok:
            raise KoboError(f"GET {url}: {resp.status_code} {resp.text[:200]}")
        return resp.json()

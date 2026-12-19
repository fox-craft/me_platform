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


class MissingToken(KoboError):
    """No KOBO_TOKEN: the pipeline would read FormBuilder anonymously, and every private form answers 404."""


class KoboClient:
    def __init__(self, server: str, token: str | None, page_size: int = 1000, timeout: int = 120,
                 session: requests.Session | None = None):
        self.server = server.rstrip("/")
        self.has_token = bool(token)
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

    def identify(self) -> dict[str, Any] | None:
        """Whose token this is: {"username", "is_superuser"}. None when the server doesn't say. A refused
        token raises, so a wrong or missing KOBO_TOKEN is named as such instead of showing up as 404s."""
        url = f"{self.server}/me/"
        try:
            resp = self.session.get(url, timeout=self.timeout)
        except requests.RequestException as e:
            raise KoboError(f"GET {url} failed: {e}") from e
        if resp.status_code in (401, 403):
            raise KoboError(f"{self.server} does not accept the pipeline's credentials ({resp.status_code}): "
                            + ("KOBO_TOKEN is wrong or expired" if self.has_token else "KOBO_TOKEN is not set"))
        if not resp.ok:
            return None
        try:
            body = resp.json()
        except ValueError:
            return None
        return {"username": body.get("username"), "is_superuser": bool(body.get("is_superuser"))}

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
            raise AssetNotFound(
                f"{url}: HTTP 404. The form does not exist on this server, or the token's user cannot see it "
                "(KoboToolbox answers 404 for a form a user has no access to)"
                + ("" if self.has_token else ". KOBO_TOKEN is not set, so this request was anonymous"))
        if resp.status_code in (401, 403):
            raise KoboError(f"GET {url}: {resp.status_code} — check KOBO_TOKEN")
        if not resp.ok:
            raise KoboError(f"GET {url}: {resp.status_code} {resp.text[:200]}")
        return resp.json()

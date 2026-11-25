#!/usr/bin/env python3
"""Load the per-module library collections (../library-collections/*.json,
built by build_module_collections.py) into a KoboToolbox server's Library:
one collection per module, each holding that module's questions and blocks.

Configuration (environment), as for kobo_sync.py:
  KOBO_URL    base URL of the KPI server, default https://kf.kobotoolbox.org
  KOBO_TOKEN  API token (Account settings -> Security -> API key)

Usage (from the library/ folder):
  python3 load_module_collections.py                 load every module
  python3 load_module_collections.py ADM RSP         load only these modules
  python3 load_module_collections.py --replace       delete and reload collections
                                                     that already exist (same name)

Without --replace, a collection whose name already exists in the account is
skipped, so the script is safe to re-run. --replace deletes the collection and
everything in it; items added to it by hand are lost.
"""
import glob
import json
import os
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
COLL_DIR = os.path.join(HERE, "..", "library-collections")
KOBO_URL = os.environ.get("KOBO_URL", "https://kf.kobotoolbox.org").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")


def api(session, method, path, **kw):
    url = path if path.startswith("http") else f"{KOBO_URL}/api/v2/{path}"
    resp = session.request(method, url, timeout=60, **kw)
    if resp.status_code >= 400:
        raise SystemExit(f"{method} {url} -> {resp.status_code}: {resp.text[:500]}")
    return resp.json() if resp.content else None


def existing_collections(session):
    found, url = {}, "assets/?q=asset_type:collection&limit=200&format=json"
    while url:
        page = api(session, "GET", url)
        for a in page["results"]:
            found.setdefault(a["name"], []).append(a)
        url = page.get("next")
    return found


def main():
    if not KOBO_TOKEN:
        raise SystemExit("Set KOBO_TOKEN (and KOBO_URL for a server other than kf.kobotoolbox.org).")
    args = sys.argv[1:]
    replace = "--replace" in args
    only = {a.upper() for a in args if not a.startswith("--")}

    session = requests.Session()
    session.headers["Authorization"] = f"Token {KOBO_TOKEN}"
    session.headers["Accept"] = "application/json"
    have = existing_collections(session)

    for path in sorted(glob.glob(os.path.join(COLL_DIR, "*.json"))):
        coll = json.load(open(path))
        if only and coll["module"] not in only:
            continue
        if coll["name"] in have:
            if not replace:
                print(f"skip   {coll['name']} (already exists; use --replace to reload)")
                continue
            for old in have[coll["name"]]:
                api(session, "DELETE", f"assets/{old['uid']}/")
        parent = api(session, "POST", "assets/", json={
            "asset_type": "collection",
            "name": coll["name"],
            "settings": {"description": coll["description"]},
            "tag_string": f"ssv,ssv-{coll['module'].lower()}",
        })
        for item in coll["items"]:
            content = {"survey": item["survey"], "choices": item["choices"], "settings": {}}
            api(session, "POST", "assets/", json={
                "asset_type": item["kind"],
                "name": item["name"],
                "content": json.dumps(content, ensure_ascii=False),
                "parent": parent["url"],
                "tag_string": ",".join(item["tags"]),
            })
        print(f"loaded {coll['name']}: {len(coll['items'])} items -> {KOBO_URL}/#/library/asset/{parent['uid']}")


if __name__ == "__main__":
    main()

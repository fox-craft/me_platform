#!/usr/bin/env python3
"""Pre-flight check for a self-hosted KoboToolbox server, before loading the SSV Library and the CAS data.

Reads the same environment variables as the loading scripts:
  KOBO_URL           main (KPI) address, e.g. https://kf.example.org
  KOBO_TOKEN         API token of the account that will own the Library and the project
  KC_URL             submission (OpenRosa) address; default: KOBO_URL with kf. replaced by kc.
  KOBO_SUBMIT_TOKEN  API token of the regular (non-superuser) account that sends the data (optional here)
  REQUESTS_CA_BUNDLE CA file, if the server's certificate comes from a private or internal authority

Changes nothing on the server: it only reads.
    python3 check_server.py
"""
import os
import sys

import requests

KOBO_URL = os.environ.get("KOBO_URL", "").rstrip("/")
KOBO_TOKEN = os.environ.get("KOBO_TOKEN")
KC_URL = os.environ.get("KC_URL", KOBO_URL.replace("//kf.", "//kc.")).rstrip("/")
SUBMIT_TOKEN = os.environ.get("KOBO_SUBMIT_TOKEN")
problems = []


def check(label, fn):
    try:
        msg = fn()
        print(f"  ok    {label}" + (f": {msg}" if msg else ""))
        return True
    except Exception as e:  # report every failure, keep going
        print(f"  FAIL  {label}: {e}")
        problems.append(label)
        return False


def get(url, token=None, **kw):
    h = {"Accept": "application/json"}
    if token:
        h["Authorization"] = f"Token {token}"
    return requests.get(url, headers=h, timeout=30, **kw)


def me(token):
    r = get(f"{KOBO_URL}/me/", token)
    r.raise_for_status()
    return r.json()


def main():
    if not KOBO_URL:
        raise SystemExit("Set KOBO_URL to your server's main address, e.g. export KOBO_URL=https://kf.example.org")
    if "kobotoolbox.org" in KOBO_URL:
        print(f"note: KOBO_URL points at the public server ({KOBO_URL}), not your own instance.")
    print(f"KOBO_URL = {KOBO_URL}\nKC_URL   = {KC_URL}\n")

    print("Server")
    check("main address answers over HTTPS", lambda: (lambda r: f"HTTP {r.status_code}")(get(f"{KOBO_URL}/api/v2/")))

    print("Owner account (KOBO_TOKEN)")
    if not KOBO_TOKEN:
        print("  FAIL  KOBO_TOKEN is not set")
        problems.append("KOBO_TOKEN")
    else:
        def owner():
            m = me(KOBO_TOKEN)
            if not m.get("username"):
                raise RuntimeError("token not accepted (no user returned)")
            return f"signed in as {m['username']}"
        if check("token accepted", owner):
            def assets():
                r = get(f"{KOBO_URL}/api/v2/assets/?limit=1", KOBO_TOKEN)
                r.raise_for_status()
                return f"{r.json().get('count', '?')} assets on this account"
            check("can list assets (API v2)", assets)

            def library():
                r = get(f"{KOBO_URL}/api/v2/assets/?q=asset_type:collection AND name__icontains:SSV&limit=50", KOBO_TOKEN)
                r.raise_for_status()
                names = [a["name"] for a in r.json().get("results", [])]
                return ", ".join(names) if names else "no SSV collection yet (expected on an empty server)"
            check("SSV collections", library)

    print("Submissions (KC_URL)")

    def formlist(base, token):
        r = get(f"{base}/formList", token, allow_redirects=True)
        if r.status_code >= 400:
            raise RuntimeError(f"HTTP {r.status_code} from {base}/formList")
        return f"HTTP {r.status_code}"

    tok = SUBMIT_TOKEN or KOBO_TOKEN
    if tok and not check("OpenRosa endpoint answers at KC_URL", lambda: formlist(KC_URL, tok)):
        if KC_URL != KOBO_URL:
            try:
                formlist(KOBO_URL, tok)
                print(f"        hint: {KOBO_URL}/formList works; set KC_URL={KOBO_URL}")
            except Exception:
                print("        hint: set KC_URL to your install's submission address (check kobo-install's domain settings)")

    print("Loader account (KOBO_SUBMIT_TOKEN)")
    if not SUBMIT_TOKEN:
        print("  skip  KOBO_SUBMIT_TOKEN not set (needed only for the data step)")
    else:
        def submitter():
            m = me(SUBMIT_TOKEN)
            if m.get("is_superuser") is True:
                raise RuntimeError(f"{m.get('username')} is a superuser; Kobo refuses its submissions. Use a regular account.")
            if KOBO_TOKEN and SUBMIT_TOKEN == KOBO_TOKEN:
                raise RuntimeError("same token as KOBO_TOKEN; use a second, regular account")
            return f"{m.get('username')}" + ("" if "is_superuser" in m else " (superuser status not reported; make sure it is a regular account)")
        check("regular account", submitter)

    print()
    if problems:
        raise SystemExit(f"{len(problems)} problem(s): fix them before loading. See README, 'Troubleshooting'.")
    print("All checks passed. Note: this cannot test the background worker; if the Library load stops with\n"
          "'did not finish in 2 minutes', the server's KPI worker (Celery) is not running.")


if __name__ == "__main__":
    main()

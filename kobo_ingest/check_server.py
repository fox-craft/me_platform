#!/usr/bin/env python3
"""Pre-flight check for a self-hosted KoboToolbox server, before loading the SSV Library and the CAS data.

Reads the same environment variables as the loading scripts:
  KOBO_URL           main (KPI) address, e.g. https://kf.example.org
  KOBO_TOKEN         API token of super_admin, the account that owns and loads the Library
  KC_URL             submission (OpenRosa) address; default: KOBO_URL with kf. replaced by kc.
  KOBO_MANAGER_TOKEN API token of the account that creates the forms (a MEL staff / Data Manager user)
  KOBO_SUBMIT_TOKEN  API token of the regular (non-superuser) enumerator that sends the data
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
MANAGER_TOKEN = os.environ.get("KOBO_MANAGER_TOKEN")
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

    def account(label, env, token, who):
        """Token accepted by the server; returns the account (or None)."""
        print(f"{label} ({env})")
        if not token:
            print(f"  FAIL  {env} is not set")
            problems.append(env)
            return None
        box = {}

        def accepted():
            m = me(token)
            if not m.get("username"):
                raise RuntimeError("token not accepted (no user returned)")
            box["m"] = m
            return f"signed in as {m['username']}" + (" (superuser)" if m.get("is_superuser") else " (regular account)")
        if not check("token accepted", accepted):
            return None
        for other_env, other in (("KOBO_TOKEN", KOBO_TOKEN), ("KOBO_MANAGER_TOKEN", MANAGER_TOKEN), ("KOBO_SUBMIT_TOKEN", SUBMIT_TOKEN)):
            if other_env != env and other and other == token:
                check(f"different account from {other_env}", lambda: (_ for _ in ()).throw(RuntimeError(f"same token as {other_env}; {who}")))
        return box["m"]

    def can_list(token):
        r = get(f"{KOBO_URL}/api/v2/assets/?limit=1", token)
        r.raise_for_status()
        return f"{r.json().get('count', '?')} assets visible to this account"

    def ssv_visible(token):
        r = get(f"{KOBO_URL}/api/v2/assets/?q=asset_type:collection AND name__icontains:SSV&limit=50", token)
        r.raise_for_status()
        names = [a["name"] for a in r.json().get("results", [])]
        if not names:
            raise RuntimeError("no SSV collection visible (load it, then share it: load_library_version.py share 1.3 --all)")
        return ", ".join(names)

    # 1. library owner
    m = account("Library owner", "KOBO_TOKEN", KOBO_TOKEN, "the owner loads the Library as super_admin")
    if m:
        check("can list assets (API v2)", lambda: can_list(KOBO_TOKEN))

        def library():
            r = get(f"{KOBO_URL}/api/v2/assets/?q=asset_type:collection AND name__icontains:SSV&limit=50", KOBO_TOKEN)
            r.raise_for_status()
            names = [a["name"] for a in r.json().get("results", [])]
            return ", ".join(names) if names else "no SSV collection yet (expected on an empty server)"
        check("SSV collections", library)
        if not m.get("is_superuser"):
            print("  note  not a superuser; the Library is shared with others from this account, which is fine, but "
                  "`share --all` lists users and needs a superuser")

    # 2. form creator
    m = account("Form manager", "KOBO_MANAGER_TOKEN", MANAGER_TOKEN, "the manager is a different account from the owner and the enumerator")
    if m:
        check("can list assets (API v2)", lambda: can_list(MANAGER_TOKEN))
        check("SSV collection shared with this account (Add from Library)", lambda: ssv_visible(MANAGER_TOKEN))
        if m.get("is_superuser"):
            print("  note  a superuser (platform Data Manager / MEL staff carry formbuilder:all-forms): fine for deploying forms, "
                  "but Kobo refuses its submissions")

    # 3. data submitter
    m = account("Enumerator (data submitter)", "KOBO_SUBMIT_TOKEN", SUBMIT_TOKEN, "use an enumerator account")
    if m:
        def regular():
            if m.get("is_superuser") is True:
                raise RuntimeError(f"{m.get('username')} is a superuser; Kobo refuses its submissions. Use a regular account.")
            return f"{m.get('username')}" + ("" if "is_superuser" in m else " (superuser status not reported; make sure it is a regular account)")
        check("regular (non-superuser) account", regular)

    print("Submissions (KC_URL)")

    def formlist(base, token):
        r = requests.get(f"{base}/formList", headers={"Authorization": f"Token {token}", "X-OpenRosa-Version": "1.0", "Accept": "*/*"},
                         timeout=30, allow_redirects=True)
        if r.status_code >= 400:
            raise RuntimeError(f"HTTP {r.status_code} from {base}/formList")
        return f"HTTP {r.status_code}, {r.text.count('<xform>')} forms listed"

    def openrosa_up():
        r = requests.get(f"{KC_URL}/formList", headers={"X-OpenRosa-Version": "1.0", "Accept": "*/*"}, timeout=30, allow_redirects=True)
        if r.status_code != 401 or "openrosa" not in r.text.lower():
            raise RuntimeError(f"expected OpenRosa's 401 'credentials were not provided' from {KC_URL}/formList, got HTTP {r.status_code}")
        return "answers (HTTP 401 without a token, as it should)"
    if not check("OpenRosa endpoint answers at KC_URL", openrosa_up) and KC_URL != KOBO_URL:
        print(f"        hint: set KC_URL to your install's submission address (check kobo-install's domain settings)")

    # the form list the submit script reads is the enumerator's: a superuser's list is every form on the server
    if SUBMIT_TOKEN:
        check("form list works with the enumerator's token", lambda: formlist(KC_URL, SUBMIT_TOKEN))
    else:
        print("  skip  form list with the enumerator's token (KOBO_SUBMIT_TOKEN not set)")

    print()
    if problems:
        raise SystemExit(f"{len(problems)} problem(s): fix them before loading. See README, 'Troubleshooting'.")
    print("All checks passed. Note: this cannot test the background worker; if the Library load stops with\n"
          "'did not finish in 2 minutes', the server's KPI worker (Celery) is not running.")


if __name__ == "__main__":
    main()

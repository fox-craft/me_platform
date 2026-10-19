#!/usr/bin/env python3
"""
Single sign-out across the platform's apps, for a realm that already exists (a new realm gets
the same from keycloak/realm/iita-realm.json).

    python3 keycloak/configure_logout.py

Sets front-channel logout on the `me-web` (the M&E app) and `kobo-kpi` (KoboToolbox) clients.
When a Keycloak session ends, from whichever app or from Keycloak itself, Keycloak's logout page
loads each client's front-channel URL in the browser, which ends that app's own session
(the app's session cookie, KPI's Django session). Idempotent. Reaches Keycloak like
keycloak/sso/configure_sso.py (same env: KEYCLOAK_URL, KEYCLOAK_ADMIN_*, root .env).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "sso"))
from configure_sso import ROOT, Keycloak, read_env  # noqa: E402


def main():
    env = {**read_env(os.path.join(ROOT, ".env")), **os.environ}
    scheme = env.get("PUBLIC_SCHEME", "http")
    domain = env.get("BASE_DOMAIN", "me.test")
    urls = {
        "me-web": env.get("APP_PUBLIC_URL", f"{scheme}://app.{domain}") + "/api/auth/frontchannel-logout",
        "kobo-kpi": env.get("KOBO_PUBLIC_URL", f"{scheme}://formbuilder.{domain}") + "/iita-sso/frontchannel-logout/",
    }
    kc = Keycloak()
    for client_id, url in urls.items():
        found = kc.call("GET", f"/clients?clientId={client_id}")
        if not found:
            print(f"No client '{client_id}', skipped")
            continue
        client = kc.call("GET", f"/clients/{found[0]['id']}")
        client["frontchannelLogout"] = True
        client.setdefault("attributes", {})["frontchannel.logout.url"] = url
        kc.call("PUT", f"/clients/{client['id']}", client)
        print(f"{client_id}: front-channel logout -> {url}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Connects an institution's single sign-on (Microsoft Entra ID, or any OpenID Connect provider)
to the platform's Keycloak realm, from one env file per institution. Nothing changes in the
apps: the M&E app, its API and KoboToolbox all sign in through Keycloak, so they all get the
institution's sign-in at once.

    python3 keycloak/sso/configure_sso.py apply keycloak/sso/<institution>.env
    python3 keycloak/sso/configure_sso.py remove <alias>
    python3 keycloak/sso/configure_sso.py list

`apply` is idempotent (re-run it after editing the env file). It sets up, in the `iita` realm:
- the identity provider (trusted emails; claims re-read at every sign-in);
- the "sso auto-link" first-login flow: a person the platform already invited (same email) is
  linked on their first SSO sign-in, without Keycloak's "account already exists" confirmation;
- role mappers: an institution role/group claim value -> a platform role (re-applied at every
  sign-in, so revoking it at the institution revokes it here);
- optionally a tenant mapper: new users from this institution start in that platform entity;
- optionally the default: everyone is sent straight to the institution's sign-in (no password form);
- the email domains whose people the platform invites to sign in with this provider (read by
  the API, kept in the provider's config as `platformEmailDomains`).

Keycloak is reached at KEYCLOAK_URL (default <PUBLIC_SCHEME>://auth.<BASE_DOMAIN> from the root
.env) as the master-realm admin (KEYCLOAK_ADMIN_USER / KEYCLOAK_ADMIN_PASSWORD, default the
root .env's KC_BOOTSTRAP_ADMIN_*). Only the Python standard library is used.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
REALM = os.environ.get("KEYCLOAK_REALM", "iita")
AUTO_LINK_FLOW = "sso auto-link"
MAPPER_PREFIX = "platform: "


def read_env(path):
    values = {}
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def csv(value):
    return [v.strip() for v in (value or "").split(",") if v.strip()]


class Keycloak:
    def __init__(self):
        root_env = read_env(os.path.join(ROOT, ".env"))
        env = {**root_env, **os.environ}
        default_url = f"{env.get('PUBLIC_SCHEME', 'http')}://auth.{env.get('BASE_DOMAIN', 'me.test')}"
        self.base = env.get("KEYCLOAK_URL", default_url).rstrip("/")
        form = urllib.parse.urlencode({
            "grant_type": "password",
            "client_id": "admin-cli",
            "username": env.get("KEYCLOAK_ADMIN_USER") or env.get("KC_BOOTSTRAP_ADMIN_USERNAME", "admin"),
            "password": env.get("KEYCLOAK_ADMIN_PASSWORD") or env.get("KC_BOOTSTRAP_ADMIN_PASSWORD", ""),
        }).encode()
        token = self._send("POST", f"{self.base}/realms/master/protocol/openid-connect/token", form,
                           "application/x-www-form-urlencoded", auth=False)
        self.token = token["access_token"]

    def _send(self, method, url, body=None, content_type="application/json", auth=True):
        request = urllib.request.Request(url, data=body, method=method)
        if body is not None:
            request.add_header("Content-Type", content_type)
        if auth:
            request.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = response.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            if e.code == 404 and method == "GET":
                return None
            raise SystemExit(f"Keycloak refused {method} {url}: {e.code} {e.read().decode()[:400]}")

    def call(self, method, path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        return self._send(method, f"{self.base}/admin/realms/{REALM}{path}", body)


def ensure_auto_link_flow(kc):
    """First broker login: create the user if their email is new, else link the existing one."""
    flows = kc.call("GET", "/authentication/flows") or []
    if not any(f["alias"] == AUTO_LINK_FLOW for f in flows):
        kc.call("POST", "/authentication/flows", {
            "alias": AUTO_LINK_FLOW, "providerId": "basic-flow", "topLevel": True, "builtIn": False,
            "description": "First SSO sign-in: create the user, or link the platform user with the same email",
        })
        flow = urllib.parse.quote(AUTO_LINK_FLOW)
        for provider in ("idp-create-user-if-unique", "idp-auto-link"):
            kc.call("POST", f"/authentication/flows/{flow}/executions/execution", {"provider": provider})
        for execution in kc.call("GET", f"/authentication/flows/{flow}/executions"):
            execution["requirement"] = "ALTERNATIVE"
            kc.call("PUT", f"/authentication/flows/{flow}/executions", execution)
        print(f"Created first-login flow '{AUTO_LINK_FLOW}'")


def discovery(kc, issuer):
    """The provider's endpoints, read by Keycloak itself from its discovery document."""
    return kc.call("POST", "/identity-provider/import-config", {
        "providerId": "oidc", "fromUrl": f"{issuer.rstrip('/')}/.well-known/openid-configuration"})


def apply(path):
    cfg = read_env(path)
    alias = cfg.get("IDP_ALIAS") or sys.exit("IDP_ALIAS is required")
    kind = cfg.get("IDP_TYPE", "entra").lower()
    if kind == "entra":
        tenant = cfg.get("ENTRA_TENANT_ID") or sys.exit("ENTRA_TENANT_ID is required for IDP_TYPE=entra")
        issuer = f"https://login.microsoftonline.com/{tenant}/v2.0"
    else:
        issuer = cfg.get("IDP_ISSUER") or sys.exit("IDP_ISSUER is required for IDP_TYPE=oidc")
    for key in ("IDP_CLIENT_ID", "IDP_CLIENT_SECRET"):
        if not cfg.get(key):
            sys.exit(f"{key} is required")

    kc = Keycloak()
    ensure_auto_link_flow(kc)
    endpoints = discovery(kc, issuer)
    role_map = {}
    for pair in csv(cfg.get("IDP_ROLE_MAP")):
        external, _, platform = pair.partition(":")
        if external and platform:
            role_map[external.strip()] = platform.strip()
    realm_roles = {r["name"] for r in kc.call("GET", "/roles")}
    unknown = sorted(set(role_map.values()) - realm_roles)
    if unknown:
        sys.exit(f"IDP_ROLE_MAP names roles the realm doesn't have: {unknown}")

    provider = {
        "alias": alias,
        "displayName": cfg.get("IDP_DISPLAY_NAME", alias),
        "providerId": "oidc",
        "enabled": True,
        "trustEmail": True,
        "storeToken": False,
        "linkOnly": False,
        "hideOnLogin": False,
        "firstBrokerLoginFlowAlias": AUTO_LINK_FLOW,
        "config": {
            **{k: v for k, v in endpoints.items() if isinstance(v, str)},
            "clientId": cfg["IDP_CLIENT_ID"],
            "clientSecret": cfg["IDP_CLIENT_SECRET"],
            "clientAuthMethod": "client_secret_post",
            "defaultScope": cfg.get("IDP_SCOPES", "openid profile email"),
            "syncMode": "FORCE",
            "validateSignature": "true",
            "useJwksUrl": "true",
            "pkceEnabled": "true",
            "pkceMethod": "S256",
            # read by the platform API: who to invite with this sign-in, and which roles it owns
            "platformEmailDomains": ",".join(d.lower().lstrip("@") for d in csv(cfg.get("IDP_EMAIL_DOMAINS"))),
            "platformManagedRoles": ",".join(sorted(set(role_map.values()))),
        },
    }
    if kc.call("GET", f"/identity-provider/instances/{alias}"):
        kc.call("PUT", f"/identity-provider/instances/{alias}", provider)
        print(f"Updated identity provider '{alias}' ({issuer})")
    else:
        kc.call("POST", "/identity-provider/instances", provider)
        print(f"Created identity provider '{alias}' ({issuer})")

    # this script's mappers are rebuilt from the env file; others (made in the console) stay
    for mapper in kc.call("GET", f"/identity-provider/instances/{alias}/mappers") or []:
        if mapper["name"].startswith(MAPPER_PREFIX):
            kc.call("DELETE", f"/identity-provider/instances/{alias}/mappers/{mapper['id']}")
    claim = cfg.get("IDP_ROLE_CLAIM", "roles")
    for external, platform in role_map.items():
        kc.call("POST", f"/identity-provider/instances/{alias}/mappers", {
            "name": f"{MAPPER_PREFIX}{claim}={external} -> {platform}",
            "identityProviderAlias": alias,
            "identityProviderMapper": "oidc-role-idp-mapper",
            "config": {"syncMode": "FORCE", "claim": claim, "claim.value": external, "role": platform},
        })
    if cfg.get("IDP_TENANT_ID"):
        kc.call("POST", f"/identity-provider/instances/{alias}/mappers", {
            "name": f"{MAPPER_PREFIX}tenant",
            "identityProviderAlias": alias,
            "identityProviderMapper": "hardcoded-attribute-idp-mapper",
            # first sign-in only: afterwards the platform owns the user's tenant
            "config": {"syncMode": "IMPORT", "attribute": "tenant_id", "attribute.value": cfg["IDP_TENANT_ID"]},
        })
    print(f"Mapped {len(role_map)} role(s){' and the tenant' if cfg.get('IDP_TENANT_ID') else ''}")

    set_default(kc, alias if cfg.get("IDP_DEFAULT", "false").lower() == "true" else None, alias)
    print(f"Redirect URI to register at the provider: {kc.base}/realms/{REALM}/broker/{alias}/endpoint")


def set_default(kc, default_alias, alias):
    """The browser flow's Identity Provider Redirector: send everyone to default_alias, or no one."""
    executions = kc.call("GET", "/authentication/flows/browser/executions")
    redirector = next(e for e in executions if e.get("providerId") == "identity-provider-redirector")
    config_id = redirector.get("authenticationConfig")
    current = kc.call("GET", f"/authentication/config/{config_id}") if config_id else None
    current_default = (current or {}).get("config", {}).get("defaultProvider")
    if default_alias:
        payload = {"alias": "default-sso", "config": {"defaultProvider": default_alias}}
        if current:
            kc.call("PUT", f"/authentication/config/{config_id}", {**current, **payload, "id": config_id})
        else:
            kc.call("POST", f"/authentication/executions/{redirector['id']}/config", payload)
        print(f"Everyone signs in with '{default_alias}' (Keycloak's password form is skipped)")
    elif current and current_default == alias:
        kc.call("DELETE", f"/authentication/config/{config_id}")
        print(f"'{alias}' is no longer the default sign-in; Keycloak's sign-in page is back")


def remove(alias):
    kc = Keycloak()
    set_default(kc, None, alias)
    if kc.call("GET", f"/identity-provider/instances/{alias}"):
        kc.call("DELETE", f"/identity-provider/instances/{alias}")
        print(f"Removed identity provider '{alias}' (its users keep their accounts, without this sign-in)")
    else:
        print(f"No identity provider '{alias}'")


def show():
    kc = Keycloak()
    executions = kc.call("GET", "/authentication/flows/browser/executions")
    redirector = next(e for e in executions if e.get("providerId") == "identity-provider-redirector")
    default = None
    if redirector.get("authenticationConfig"):
        default = kc.call("GET", f"/authentication/config/{redirector['authenticationConfig']}")["config"].get(
            "defaultProvider")
    for idp in kc.call("GET", "/identity-provider/instances") or []:
        config = idp.get("config", {})
        print(f"{idp['alias']}: {idp.get('displayName')} enabled={idp.get('enabled')}"
              f"{' DEFAULT' if idp['alias'] == default else ''} domains={config.get('platformEmailDomains') or '-'}"
              f" roles={config.get('platformManagedRoles') or '-'}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "apply" and len(sys.argv) == 3:
        apply(sys.argv[2])
    elif command == "remove" and len(sys.argv) == 3:
        remove(sys.argv[2])
    elif command == "list":
        show()
    else:
        sys.exit(__doc__)

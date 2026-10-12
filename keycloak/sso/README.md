# Institutional single sign-on

Every app of the platform (the M&E app, its API, KoboToolbox's FormBuilder) signs in through
Keycloak. An institution's SSO is therefore connected **once, in Keycloak**: no app code, image
or app setting changes. People can keep signing in with email and password, sign in with their
institution's account, or (for an SSO-only deployment) only the latter.

## Connect an institution (Microsoft Entra ID)

1. **In Entra** (Azure portal → App registrations → New registration), for the institution's tenant:
   - Redirect URI (Web): `https://auth.<BASE_DOMAIN>/realms/iita/broker/<IDP_ALIAS>/endpoint`
     (the script prints it).
   - Certificates & secrets → New client secret.
   - Token configuration → Add optional claim → ID token → `email`.
   - App roles → create one per platform role you want to hand out, e.g. Value `ME.MealManager`.
     Then Enterprise applications → the app → Users and groups → assign the roles to groups.
     (App roles arrive by name in the `roles` claim; prefer them over the `groups` claim, which
     carries ids and is dropped for users in many groups.)
2. **Describe it**: `cp keycloak/sso/entra.env.example keycloak/sso/<institution>.env`, then set
   the tenant id, client id and secret, email domains, role map and (optionally) tenant and default.
3. **Apply**: `python3 keycloak/sso/configure_sso.py apply keycloak/sso/<institution>.env`
   (needs the root `.env`'s Keycloak admin, or `KEYCLOAK_URL` / `KEYCLOAK_ADMIN_USER` /
   `KEYCLOAK_ADMIN_PASSWORD`). Re-run it after any change; `list` shows what's connected, `remove
   <alias>` disconnects it (users keep their accounts).

Any other OpenID Connect provider (Google Workspace, another Keycloak, Okta, …) works the same
with `IDP_TYPE=oidc` and `IDP_ISSUER`.

## What it does

| Setting | Effect |
|---|---|
| `IDP_DEFAULT=true` | Everyone goes straight to the institution's sign-in; Keycloak's password form is skipped (Keycloak's *Identity Provider Redirector*). Use for SSO-only deployments. Otherwise the sign-in page shows a button for it. |
| `IDP_EMAIL_DOMAINS` | People invited from Identity & Access with these domains get "sign in with your organisation account" (no password to set) instead of a set-password link. |
| `IDP_ROLE_MAP` | Institution role → platform role, re-read at every sign-in. These roles belong to the institution: granted and revoked there; the platform's own role sync leaves them alone. Roles an admin assigns in the platform add to them. |
| `IDP_TENANT_ID` | New people from the institution start in this platform entity. With roles and a tenant they can use the platform on first sign-in; without, they become an access request. |
| first-login flow `sso auto-link` | Someone already invited by the platform (same email) is linked on their first SSO sign-in, without Keycloak's "account already exists" confirmation. Only for providers that verify emails (trusted here). |

## Notes

- With `IDP_DEFAULT=true` nobody can use a password, including the platform's bootstrap super
  admin: map an institution role to `SUPER_ADMIN` first, or keep the default off. To get the
  password form back: `remove`, or re-apply with `IDP_DEFAULT=false`.
- Signing out of the platform ends the Keycloak session, not the institution's (Microsoft keeps
  the user signed in to Microsoft, as with any app using it).
- `keycloak/sso/*.env` is gitignored: it holds the client secret. Keep it with the deployment's
  other secrets.

# Single sign-on (Microsoft Entra)

Institutional sign-in is connected **once, in Keycloak**: no app code, image or setting changes, and the app, its API and
FormBuilder all get it at once. People can still sign in with email and password, or (SSO-only) only with the institution.

The step-by-step runbook is `keycloak/sso/RUNBOOK.md`; this page is the overview.

## What you need from the Entra administrator

Directory (tenant) ID, application (client) ID, a client secret **value** (note its expiry), the email domains, and the
App roles to hand out.

## 1. Register the app in Entra

1. App registrations → New registration, this directory only.
2. **Redirect URI (Web):** `https://auth.<domain>/realms/iita/broker/<IDP_ALIAS>/endpoint` (alias `iita-entra`; do not
   change it later).
3. **Certificates & secrets:** new client secret; copy the *Value*.
4. **API permissions:** `openid`, `profile`, `email`, with admin consent.
5. **Token configuration:** optional claim `email` (and `given_name`, `family_name`) on the ID token.
6. **App roles:** one per platform role (for example `ME.MealManager`); assign them to groups under Enterprise
   applications. Recommended: *Assignment required = Yes*.

## 2. Describe and apply

```sh
cp keycloak/sso/entra.env.example keycloak/sso/iita.env      # gitignored: it holds the secret
# fill in: tenant id, client id/secret, email domains, role map, optional tenant, IDP_DEFAULT=false
python3 keycloak/sso/configure_sso.py apply keycloak/sso/iita.env
python3 keycloak/sso/configure_sso.py list
```

`apply` is idempotent; re-run after any change. The script reads the root `.env` and the Keycloak admin login (or
`KEYCLOAK_URL`, `KEYCLOAK_ADMIN_USER`, `KEYCLOAK_ADMIN_PASSWORD`).

| Setting | Effect |
|---|---|
| `IDP_DEFAULT=false` | adds a **button**; passwords still work. Start here |
| `IDP_DEFAULT=true` | everyone goes straight to Microsoft; the password form is skipped (SSO-only) |
| `IDP_EMAIL_DOMAINS` | invitations to these domains say "sign in with your organisation account" |
| `IDP_ROLE_MAP` | Entra app role → platform role, re-read at **every sign-in**; revoking it at the institution revokes it here |
| `IDP_TENANT_ID` | new people from the institution start in this organisation; without it a new person with no role becomes an access request |

An invited user whose email matches is **linked automatically** on first sign-in (no "account already exists" page).

## Test locally first

Entra only accepts https redirect URIs (apart from `localhost`), and the local stack is plain http, so rehearse the
platform's side with a stand-in OpenID Connect provider: a second Keycloak realm connected with `IDP_TYPE=oidc`. The
runbook has the steps and a 10-row checklist (auto-link, roles, access request, tenant, FormBuilder, sign-out).

## Roll out in production

1. Preflight: the password sign-in works for `super_admin`, KPI's break-glass login works, a Keycloak backup exists.
2. Apply with `IDP_DEFAULT=false`; test with one pilot user, then one user **without** an app role (should be refused or
   become an access request, never silently get access).
3. Roll out. For SSO-only, first confirm `ME.SuperAdmin` maps to `SUPER_ADMIN` and a real person holds it: with
   `IDP_DEFAULT=true` nobody can use a password, including the bootstrap super admin.

## Roll back

`IDP_DEFAULT=false` and `apply`, or `configure_sso.py remove <alias>` (users keep their accounts). Complete lock-out:
Keycloak's master-realm admin console, or the KPI break-glass login.

## Troubleshooting

| Symptom | Cause |
|---|---|
| `AADSTS50011` redirect URI mismatch | the registered URI differs from the one the script prints (scheme, host or alias) |
| `AADSTS7000215` invalid secret | the secret **ID** was pasted, or it expired; use the **Value** |
| `AADSTS50105` not assigned to a role | assignment is required and the person has no app role |
| Signed in but no roles | no app role, or `IDP_ROLE_MAP` does not match the role *Value* exactly (case-sensitive) |
| A duplicate user appears | the `email` claim is missing or differs from the invitation |
| Names blank | add `given_name` and `family_name` optional claims |

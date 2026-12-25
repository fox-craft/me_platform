# Runbook: connect Amilen's Microsoft Entra ID sign-in (local test, then production)

Written for whoever connects the institution's single sign-on. It builds on [README.md](README.md), which
explains what each setting does. SSO is connected **once, in Keycloak**: no app code, image or app setting
changes, and the M&E app, its API and KoboToolbox's FormBuilder all get it at once.

## 0. What you need from the Entra administrator

| Item | Where it comes from |
|---|---|
| **Directory (tenant) ID** | App registration → Overview |
| **Application (client) ID** | App registration → Overview |
| **Client secret value** | Certificates & secrets → New client secret. Copy the **Value** (shown once), not the Secret ID. Note its expiry date. |
| The email domains of the people who will sign in | for example `iita.org` |
| The App roles you want, and which groups get them | see step 1 |

## 1. Register the application in Entra (the Entra administrator)

Azure portal → Microsoft Entra ID → App registrations → **New registration**.

1. **Name** e.g. "Amilen M&E Platform". Supported account types: *this organizational directory only*.
2. **Redirect URI** (platform: Web), one per environment:

   | Environment | Redirect URI |
   |---|---|
   | Production | `https://auth.<BASE_DOMAIN>/realms/iita/broker/<IDP_ALIAS>/endpoint` |

   `IDP_ALIAS` is `iita-entra` unless you change it in the env file; **don't change it later**, because it is part
   of this URI. The script prints the exact URI when you apply.
3. **Certificates & secrets** → New client secret → copy the value.
4. **API permissions**: Microsoft Graph delegated `openid`, `profile`, `email` (the defaults) → *Grant admin consent*.
5. **Token configuration** → Add optional claim → token type **ID** → `email` (add `family_name` and
   `given_name` if offered, so people's names arrive).
6. **App roles** → create one role per platform role you will hand out. *Value* is what the platform maps, for
   example:

   | Entra app role (Value) | Platform role |
   |---|---|
   | `ME.SuperAdmin` | `SUPER_ADMIN` |
   | `ME.Admin` | `ADMIN` |
   | `ME.MealManager` | `MEL_STAFF` |
   | `ME.ProgramLeader` | `PROGRAM_LEADER` |
   | `ME.ProjectLeader` | `PROJECT_LEADER` |
   | `ME.DataManager` | `DATA_MANAGER` |
   | `ME.Enumerator` | `ENUMERATOR` |
   | `ME.Viewer` | `SENIOR_MANAGEMENT` |

   Then **Enterprise applications** → the app → *Users and groups* → assign each role to a group (or users).
   Use app roles rather than the `groups` claim: they arrive by name in the `roles` claim, while the groups
   claim carries ids and is dropped for people in many groups.
7. Recommended: Enterprise applications → the app → Properties → **Assignment required = Yes**, so only people
   assigned a role can sign in at all.

## 2. Describe it

```sh
cp keycloak/sso/entra.env.example keycloak/sso/iita.env      # gitignored: it holds the client secret
```

Fill in `keycloak/sso/iita.env`:

| Key | Value |
|---|---|
| `IDP_ALIAS` | `iita-entra` |
| `IDP_DISPLAY_NAME` | the button label, e.g. `Amilen Microsoft account` |
| `IDP_TYPE` | `entra` |
| `ENTRA_TENANT_ID` | the directory id |
| `IDP_CLIENT_ID`, `IDP_CLIENT_SECRET` | from step 0 |
| `IDP_EMAIL_DOMAINS` | `iita.org` (invited people with these domains get "sign in with your organisation account" instead of a set-password link) |
| `IDP_ROLE_CLAIM`, `IDP_ROLE_MAP` | `roles` and `<Entra value>:<platform role>` pairs. The right side must be a role the realm has; the script refuses unknown names. |
| `IDP_TENANT_ID` | optional: the platform entity (tenant) id that new Amilen people start in. Without it, a new person with no role becomes an access request. |
| `IDP_DEFAULT` | **`false` first.** See below. |

`IDP_DEFAULT=false` adds a "Sign in with Amilen Microsoft account" button next to the normal sign-in, so nobody
is locked out while you test. `true` sends everyone straight to Microsoft and skips the password form, so use it
only at the end of step 4.

## 3. Test it locally first

### 3a. What can and cannot be tested locally

Microsoft Entra accepts a redirect URI only over **https**, apart from `http://localhost`. The local stack
serves Keycloak at `http://auth.me.test`, so Entra will refuse that redirect URI and a real Microsoft sign-in
does not work on the default local stack. (I have not tried to put local HTTPS on the gateway.) Test the
**platform's side**, which is the part that can go wrong, with a stand-in identity provider; test the real
Microsoft sign-in on the production hostname in step 4 with `IDP_DEFAULT=false`.

### 3b. Stand-in provider: a second realm in the local Keycloak

The script's `IDP_TYPE=oidc` works with any OpenID Connect provider, including another realm of the same
Keycloak. This exercises the same mappers, first-login flow, invitation behaviour and role mapping.

1. Start the stack as in [LOCAL-DEV.md](../../LOCAL-DEV.md) and sign in to `http://auth.me.test/admin` as the
   master-realm admin.
2. Create a realm `fake-entra`. In it:
   - **Realm roles**: create `ME.MealManager` and `ME.Enumerator` (the values you will map).
   - **Users**: create two users with *Email verified* on and a password, e.g. `anne@iita.org` and
     `new.person@iita.org`; give `anne` the role `ME.MealManager`.
   - **Clients** → create client `iita-platform`: *Client authentication* on, valid redirect URI
     `http://auth.me.test/realms/iita/broker/test-entra/endpoint`. Copy its secret from the Credentials tab.
   - On that client: Client scopes → `iita-platform-dedicated` → Add mapper → *User Realm Role*: token claim
     name `roles`, multivalued, add to ID token on.
3. Copy the env file and fill it in for the stand-in:

   ```sh
   cp keycloak/sso/entra.env.example keycloak/sso/test.env
   ```

   ```
   IDP_ALIAS=test-entra
   IDP_DISPLAY_NAME=Test institution
   IDP_TYPE=oidc
   IDP_ISSUER=http://auth.me.test/realms/fake-entra
   IDP_CLIENT_ID=iita-platform
   IDP_CLIENT_SECRET=<the client secret>
   IDP_EMAIL_DOMAINS=iita.org
   IDP_ROLE_MAP=ME.MealManager:MEL_STAFF,ME.Enumerator:ENUMERATOR
   IDP_DEFAULT=false
   ```

4. Apply and list it:

   ```sh
   python3 keycloak/sso/configure_sso.py apply keycloak/sso/test.env
   python3 keycloak/sso/configure_sso.py list
   ```

   The script reads the root `.env` (`BASE_DOMAIN=me.test`, the Keycloak admin). It creates the provider, the
   `sso auto-link` first-login flow and the role mappers. If it cannot fetch the issuer's discovery document over
   plain http, run Keycloak in `start-dev` (the local default) or report the error.

### 3c. What to check locally

| # | Check | Expect |
|---|---|---|
| 1 | Open `http://app.me.test` in a private window | Keycloak's sign-in page shows a button "Test institution" next to the password form |
| 2 | Invite `anne@iita.org` first (Identity & Access → Users → invite, with a role), then sign in with the button as `anne` | She is signed in to her **existing** platform user; no "account already exists" page (the auto-link flow) |
| 3 | In the invitation email for an `@iita.org` address | It says to sign in with the organisation account; there is no set-password link |
| 4 | Sign in as `anne` with `ME.MealManager` assigned | Her roles in the platform include `MEL_STAFF` |
| 5 | Remove the role from `anne` in `fake-entra`, sign out and in again | `MEL_STAFF` is gone: the institution owns mapped roles |
| 6 | First sign-in of `new.person@iita.org` with no role and no `IDP_TENANT_ID` | Refused with "account not provisioned"; an access request appears under Identity & Access (and `APP_ACCESS_REQUEST_EMAILS` is mailed) |
| 7 | Set `IDP_TENANT_ID` and give them `ME.Enumerator`, apply again, sign in | They are created in that entity with the role |
| 8 | Open `http://formbuilder.me.test` and sign in with the button | Same identity; the FormBuilder account follows the platform's permissions |
| 9 | Sign out of the app, then reload FormBuilder | Both are signed out (single sign-out) |
| 10 | `IDP_DEFAULT=true`, apply, open the app | Straight to the provider; the password form is skipped. Set it back to `false` and apply |

Remove the stand-in when done: `python3 keycloak/sso/configure_sso.py remove test-entra`, then delete the
`fake-entra` realm.

## 4. Production

Where: run the commands **on the production server** from the repo directory, or from a machine that can reach
Keycloak by setting `KEYCLOAK_URL`, `KEYCLOAK_ADMIN_USER` and `KEYCLOAK_ADMIN_PASSWORD`. By default the script reads
the server's root `.env` (`PUBLIC_SCHEME`, `BASE_DOMAIN`, `KC_BOOTSTRAP_ADMIN_*`).

### 4.1 Before you start

- [ ] The Entra app registration is done (step 1) with the production redirect URI
      `https://auth.<BASE_DOMAIN>/realms/iita/broker/iita-entra/endpoint`.
- [ ] You can sign in with the password form as `super_admin` **and** reach Kobo's break-glass login
      (`https://formbuilder.<domain>/accounts/login/?local=1`). That is your way back in if SSO misbehaves.
- [ ] A Keycloak backup exists (the `keycloak` database, as in [DEPLOYMENT.md](../../DEPLOYMENT.md)).
- [ ] `keycloak/sso/iita.env` is on the server, with `IDP_DEFAULT=false`, and is not committed.
- [ ] If you will later switch to SSO-only: at least one Entra app role is mapped to `SUPER_ADMIN`
      (`ME.SuperAdmin`), and a real person holds it.

### 4.2 Apply with the button only

```sh
python3 keycloak/sso/configure_sso.py apply keycloak/sso/iita.env
python3 keycloak/sso/configure_sso.py list
```

The script is idempotent: rerun it after any change to the env file. Check that the redirect URI it prints
matches the one registered in Entra exactly (scheme, host and alias).

### 4.3 Test with one pilot user

1. Give a pilot user the Entra app role (and a platform invitation if they should already exist).
2. In a private window open `https://app.<BASE_DOMAIN>`, choose the Microsoft button, sign in at Microsoft.
3. Confirm: they land in the app; their platform roles include the mapped ones; the platform user is the existing
   one (no duplicate); FormBuilder opens without another sign-in; signing out of the app signs out of Kobo.
4. Test a user **without** an app role: they should be refused (with assignment required) or become an access
   request, never silently get access.

### 4.4 Roll out

- Tell the institution's people to use the Microsoft button, or invite them from Identity & Access; invitations to
  `IDP_EMAIL_DOMAINS` already say "sign in with your organisation account".
- Partners and enumerators outside the institution keep signing in with a password.
- **SSO-only (optional):** set `IDP_DEFAULT=true` in the env file and run `apply` again. Everyone, including
  the bootstrap `super_admin`, is then sent to Microsoft and can no longer use a password, so first confirm the
  `ME.SuperAdmin` mapping works.

### 4.5 Roll back

| Problem | Action |
|---|---|
| People are stuck in SSO-only | set `IDP_DEFAULT=false` and `apply`, or run the script's `remove iita-entra`: the password form is back at once |
| Remove the connection | `python3 keycloak/sso/configure_sso.py remove iita-entra`: users keep their accounts, without this sign-in |
| Complete lock-out | the Keycloak admin console on the master realm, or the Kobo break-glass `?local=1` |

## 5. Keeping it running

- **Client secret expiry.** Entra secrets expire (commonly within 24 months). Create the new secret before the old
  one expires, put it in `keycloak/sso/iita.env` and run `apply`. Put the expiry date in a calendar.
- **Changing role mappings.** Edit `IDP_ROLE_MAP`, then `apply`. Mapped roles are re-read at every sign-in.
- **Adding a role.** Create the app role in Entra and assign it to a group, then add its pair to `IDP_ROLE_MAP`.
- **Realm re-created.** A recreated `iita` realm has no provider: run `apply` again.

## 6. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Microsoft: `AADSTS50011` redirect URI mismatch | The URI in Entra differs from the one Keycloak sends (https vs http, the host, or the alias). Copy the one the script prints. |
| Microsoft: `AADSTS7000215` invalid client secret | The secret **ID** was pasted, or it has expired. Use the secret **Value**. |
| Microsoft: `AADSTS50105` user not assigned to a role | *Assignment required* is on and the person has no app role. Assign them in Enterprise applications. |
| Signed in, but no platform roles | The `roles` claim is empty: the person has no app role, or `IDP_ROLE_MAP` doesn't list their role's *Value* exactly (it is case-sensitive). |
| Keycloak shows "account already exists" on first sign-in | The `sso auto-link` flow isn't the provider's first-login flow. Run `apply` again. |
| "Account not provisioned" (403) after sign-in | The person is new, has no mapped role (or no `IDP_TENANT_ID`), so they became an access request. An admin approves them under Identity & Access, or fix the mapping. |
| A duplicate platform user was created | The email claim was missing or different from the invitation. Add the `email` optional claim (step 1.5) and make sure the invited address matches the Microsoft one. |
| Names are blank | Add the `given_name` and `family_name` optional claims. |
| The button does not appear | `python3 keycloak/sso/configure_sso.py list` should show it enabled; check `IDP_DEFAULT` isn't redirecting everyone. |

# Deploying to a server

A checklist version of the production runbook. Commands marked **(server)** run on the Linux server, in the repository
root (for example `/opt/iita-me-platform`). The full text, with every setting, is `DEPLOYMENT.md`.

## 1. Prepare

- [ ] DNS A records for `app`, `auth`, `formbuilder`, `kc`, `ee` → the server.
- [ ] One TLS certificate covering the five names (certbot, or a wildcard).
- [ ] Firewall: 80/443 open; 5432, 5000, 3000, 8081 closed; allow 443 from Docker's bridge ranges
      (`ufw allow from 172.16.0.0/12 to any port 443 proto tcp`).
- [ ] An SMTP account for invitations and password resets.
- [ ] Docker 24+ with Compose v2.24+, git, python3, curl, openssl.

## 2. Get the code and secrets **(server)**

```sh
git clone <repo-url> /opt/iita-me-platform && cd /opt/iita-me-platform
git submodule update --init me_data            # KoboToolbox, pinned
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env
cp kobo_pipeline/.env.example kobo_pipeline/.env
chmod 600 .env backend/.env frontend/.env kobo_pipeline/.env
```

Generate each secret once (`openssl rand -hex 32`) and keep them in a password manager. Key settings in `.env`:
`COMPOSE_PROJECT_NAME`, `COMPOSE_FILE`, `GATEWAY_PORT`, `BASE_DOMAIN`, `PUBLIC_SCHEME=https`,
`KC_START_COMMAND=start`, `KC_SSL_REQUIRED=all`, the Keycloak passwords and client secrets, `KOBO_URL`,
`KOBO_SERVICE_TOKEN`. See [Secrets and credentials](secrets.md).

## 3. The server's nginx

One server block for the five names that sends **everything** to `http://127.0.0.1:8081` with `Host`,
`X-Forwarded-Proto https`, `X-Forwarded-Host`, `X-Forwarded-Port 443` and large header buffers, a 100 MB body limit
and 300 s timeouts. Then `sudo nginx -t && sudo systemctl reload nginx`. A ready-to-copy file is in
`deploy/<domain>/host-nginx.conf`.

## 4. Start the platform **(server)**

```sh
docker compose config --quiet          # validates .env and the overlay
docker compose build
docker compose up -d
docker compose ps
docker compose logs -f keycloak meapi  # until both report started
```

Startup order is automatic: database → Keycloak's database → Keycloak (imports the `iita` realm on first start only)
→ API (creates the schema, the super admin and their Keycloak account) → frontend.

Smoke test:

```sh
curl -sI https://auth.<domain>/realms/iita/.well-known/openid-configuration | head -1   # 200
curl -sI https://app.<domain>/ | head -3                                                # 307 → /login
curl -sI https://app.<domain>/guides/ | head -1                                          # 200 (documentation)
```

## 5. Start KoboToolbox **(server)**, after the platform

```sh
./kobo/kobo.sh generate
chmod -R go-rwx kobo-env
./kobo/kobo.sh build-theme       # 10–20 minutes the first time
./kobo/kobo.sh up
```

Then in KPI copy a service user's API key into `kobo_pipeline/.env` as `KOBO_TOKEN` and
`docker compose up -d kobo_pipeline`. See [KoboToolbox operations](kobo-operations.md).

## 6. First-day hardening in Keycloak

Create a named admin with 2FA and delete the bootstrap admin; remove the `localhost` redirect URIs from the `me-web`
client; set the realm display and SMTP and test it; change the platform super admin's password; restrict the admin
console to your office or VPN.

## 7. Seed and accept

Set `APP_SEED_COREV2=true` for the first start of a new database to load the production framework (KPIs, programs,
units, targets). Then run the acceptance checks: sign-in, launcher → FormBuilder without a second login, link a form
and assign a collector, submit through Enketo, run the pipeline, sign out of one app and confirm the others sign out.

## 8. Connect the institution's sign-in

[Single sign-on](sso.md) (Microsoft Entra), optional.

# Deploying on amilenafrica.com

The platform runs as Docker containers behind its own gateway container; this server's nginx only ends
TLS and forwards to that gateway. Step-by-step guide: `DEPLOYMENT-GATEWAY.md` at the repository root (the full runbook is `DEPLOYMENT.md`);
this folder's files are their examples filled in for amilenafrica.com.

| Hostname | What | Behind the gateway |
|---|---|---|
| `app.amilenafrica.com` | the M&E app (`/`) and its API (`/meapi/`) | `frontend:3000`, `meapi:5000` |
| `auth.amilenafrica.com` | Keycloak: sign-in, account and admin consoles | `keycloak:8080` |
| `formbuilder.amilenafrica.com` | KoboToolbox KPI (form builder) | `kobo-nginx` |
| `kc.amilenafrica.com` | KPI's OpenRosa endpoint (KoboCollect, Enketo submissions) | `kobo-nginx` |
| `ee.amilenafrica.com` | Enketo web forms | `kobo-nginx` |

## For whoever sets up the server's nginx (IT)

1. **DNS**: A (and AAAA if used) records for the five hostnames above, pointing to this server.
2. **Certificate**: one certificate covering the five names (or a `*.amilenafrica.com` wildcard).
   With certbot and the webroot used by `host-nginx.conf`:
   ```sh
   sudo certbot certonly --webroot -w /var/www/certbot --cert-name amilenafrica.com \
     -d app.amilenafrica.com -d auth.amilenafrica.com -d formbuilder.amilenafrica.com \
     -d kc.amilenafrica.com -d ee.amilenafrica.com
   ```
   (Before the HTTPS server block exists, either comment it out for the first run or use `--standalone`
   / `--nginx`; any method is fine as long as the files end up at
   `/etc/letsencrypt/live/amilenafrica.com/`, the paths in the config.)
3. **nginx**: copy `host-nginx.conf` to `/etc/nginx/conf.d/amilenafrica.conf`, then
   ```sh
   sudo nginx -t && sudo systemctl reload nginx
   ```
   It forwards all five hostnames, Host header kept, to `127.0.0.1:8081`, where the platform's gateway
   listens (only on the loopback interface). If port 8081 is taken, tell the platform admin: it is
   `GATEWAY_PORT` in the platform's `.env`, and the `proxy_pass` line must match it.
4. **Containers must reach these hostnames over https** (Keycloak sign-in, Enketo): the platform maps
   the names to the host (`extra_hosts … host-gateway`), so nginx must listen on 443 on the Docker bridge
   address too (a plain `listen 443` on all interfaces does) and the firewall must let the Docker
   bridges reach 443 (`DEPLOYMENT.md` §6). The certificate must be valid for the names.
5. **Check** (from anywhere, once the platform is up):
   ```sh
   curl -sI  https://auth.amilenafrica.com/realms/iita/.well-known/openid-configuration | head -1   # 200
   curl -sI  https://app.amilenafrica.com/ | head -3                                                # 307 -> /login
   curl -sI  http://app.amilenafrica.com | head -1                                                  # 301 -> https
   ```

## For the platform admin

The settings that carry the domain (secrets are `<generate>`, create each with `openssl rand -hex 32`):

| Copy | To | Domain settings in it |
|---|---|---|
| `root.env` | `.env` | `BASE_DOMAIN`, `PUBLIC_SCHEME`, `KOBO_URL` |
| `backend.env` | `backend/.env` | `APP_FRONTEND_URL`, `APP_EMAIL_ORIGIN` |
| `frontend.env` | `frontend/.env` | none (the app's URLs come from `.env` through `docker-compose.yml`) |
| `kobo_pipeline.env` | `kobo_pipeline/.env` | `KOBO_SERVER` |

Then follow `DEPLOYMENT.md` §7 (start the platform), §7.1 (seed), §8 (KoboToolbox). Keep these files
`chmod 600`; they are gitignored once copied to their real names.

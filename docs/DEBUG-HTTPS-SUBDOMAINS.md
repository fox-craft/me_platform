# Debug & fix: "Not Secure" site, Keycloak unreachable after enabling subdomains

Applies to the production setup in [DEPLOYMENT.md](../DEPLOYMENT.md) (host nginx ends TLS and proxies to the gateway on `127.0.0.1:GATEWAY_PORT`; containers reach the public hostnames through `extra_hosts … :host-gateway`).

## Symptoms

| Where | Message |
|---|---|
| Browser, `app.<domain>` | Chrome "Not Secure" / "This site doesn't support a secure connection" |
| `meapi` log | `Provisioning <user> in KEYCLOAK failed … I/O error on POST request for "https://auth.<domain>/realms/iita/protocol/openid-connect/token": Connection refused` |
| `meapi` log (later) | `… SSLException: Unsupported or unrecognized SSL message` |
| `meapi` log (end) | `Gave up provisioning <user> in KEYCLOAK … after 28 attempts` (KOBO target for the same user succeeded) |

Typical trigger: the stack was started **before** the DNS records, certificate and nginx server blocks for the five subdomains (`app`, `auth`, `formbuilder`, `kc`, `ee`) existed.

## What it means

The containers and the browser both need `https://<sub>.<domain>` to be answered by the host nginx **with TLS and a valid certificate**.

- `Connection refused` → nothing was listening on host port 443 (or the firewall blocked the Docker bridge).
- `Unsupported or unrecognized SSL message` → something answered on 443 **in plain HTTP** (a `listen 443;` without `ssl`).
- Browser "Not Secure" → the name is served over plain HTTP, or has no working 443 block.
- The gateway and Keycloak themselves are usually fine; the break is in front of them.

## Diagnose (run on the server)

1. **What listens, and does the gateway answer?**
   ```bash
   sudo ss -tlnp | grep -E ':(80|443|8081)\b'
   curl -sI http://127.0.0.1:8081 -H 'Host: app.<domain>' | head -3     # expect 307 (→ /login) or 200
   ```
   443 must be nginx on `0.0.0.0` (not `127.0.0.1`); 8081 must be `127.0.0.1` only.

2. **Does nginx have duplicate or non-TLS blocks for these names?**
   ```bash
   sudo nginx -T 2>&1 | grep -E 'conflicting server name|server_name|listen|ssl_certificate'
   sudo nginx -T 2>/dev/null | grep -n '^# configuration file'
   ls -l /etc/nginx/sites-enabled/ /etc/nginx/conf.d/
   ```
   Red flags:
   - `conflicting server name "<name>" on 0.0.0.0:443, ignored`: two blocks claim the same names; nginx silently drops one.
   - `listen 443;` or `listen [::]:443;` without `ssl`.
   - `ssl_certificate` lines commented out.
   - A `listen 80 default_server` block that serves the app instead of redirecting.

3. **Does the certificate cover all five names?**
   ```bash
   sudo certbot certificates
   echo | openssl s_client -connect 127.0.0.1:443 -servername auth.<domain> 2>/dev/null | openssl x509 -noout -subject -ext subjectAltName
   ```

4. **From the host and from inside a container:**
   ```bash
   curl -sI https://auth.<domain>/realms/iita/.well-known/openid-configuration | head -1   # 200
   docker exec me-ui wget -qO- https://auth.<domain>/realms/iita/.well-known/openid-configuration | head -c 80
   docker inspect meapi | grep -A6 ExtraHosts      # the five names → host-gateway
   grep -E 'COMPOSE_FILE|BASE_DOMAIN|PUBLIC_SCHEME' .env
   ```
   `COMPOSE_FILE` must be `docker-compose.yml:docker-compose.prod.yml`, `PUBLIC_SCHEME=https`.

## Fix

1. **Leave exactly one set of server blocks for the five names.** Remove (or `rm` the symlink in `sites-enabled`) the duplicate file, so `nginx -T` shows no `conflicting server name` warnings.

2. **Certificate for all five names** (each needs a DNS A record to this server):
   ```bash
   sudo certbot certonly --nginx --cert-name <domain-of-existing-cert> --expand \
     -d app.<domain> -d auth.<domain> -d formbuilder.<domain> -d kc.<domain> -d ee.<domain>
   ```

3. **443 block: TLS on, on all interfaces, proxying to the gateway** (take the full `location` and header set from DEPLOYMENT.md §5):
   ```nginx
   server {
       listen 443 ssl;
       listen [::]:443 ssl;
       server_name app.<domain> auth.<domain> formbuilder.<domain> kc.<domain> ee.<domain>;

       ssl_certificate     /etc/letsencrypt/live/<cert-name>/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/<cert-name>/privkey.pem;

       location / {
           proxy_pass http://127.0.0.1:8081;               # GATEWAY_PORT
           proxy_set_header Host $host;
           proxy_set_header X-Forwarded-Proto https;
           proxy_set_header X-Forwarded-Host $host;
           proxy_set_header X-Forwarded-Port 443;
           # … remaining directives from DEPLOYMENT.md §5
       }
   }
   ```

4. **80 block only redirects:**
   ```nginx
   server {
       listen 80;
       listen [::]:80;
       server_name app.<domain> auth.<domain> formbuilder.<domain> kc.<domain> ee.<domain>;
       location /.well-known/acme-challenge/ { root /var/www/certbot; }
       location / { return 301 https://$host$request_uri; }
   }
   ```

5. **Firewall: let the Docker bridges reach 443** (ufw example; adapt for firewalld/iptables):
   ```bash
   sudo ufw allow from 172.16.0.0/12 to any port 443 proto tcp
   ```

6. **Reload nginx:** `sudo nginx -t && sudo systemctl reload nginx`.

7. **If `.env` (`BASE_DOMAIN`, `PUBLIC_SCHEME`) changed since the first start**, recreate the containers: `docker compose up -d --force-recreate`. For Kobo, re-run `./kobo/kobo.sh generate` then `./kobo/kobo.sh up`. The Keycloak realm keeps the URLs it was imported with: fix the `me-web` / `kobo-kpi` redirect URIs in the admin console, or recreate the realm (see the Keycloak recreation doc).

8. **Retry the failed provisioning.** A task that reached FAILED is not retried automatically. Use the retry button on the admin Users page, or `POST /meapi/users/{id}/provisioning/retry`. Restarting `meapi` also re-queues the bootstrap admin, but check the result.

## Verify

```bash
sudo nginx -T 2>&1 | grep -c 'conflicting server name'          # 0
curl -sI http://app.<domain> | head -2                          # 301 → https
curl -sI https://app.<domain> | head -3                         # 307 → /login
curl -s  https://auth.<domain>/realms/iita/.well-known/openid-configuration | grep -o '"issuer":"[^"]*"'
docker exec me-ui wget -qO- https://auth.<domain>/realms/iita/.well-known/openid-configuration | head -c 80
docker compose logs meapi | grep -i provision | tail          # "Provisioned … in KEYCLOAK"
```
Then sign in at `https://app.<domain>` with `APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`.

## Quick reference

| Error | Cause | Fix step |
|---|---|---|
| `Connection refused` to `https://auth.…` | No listener on 443, or Docker bridge blocked | 3, 5 |
| `Unsupported or unrecognized SSL message` | `listen 443;` without `ssl` (plain HTTP on 443) | 1, 3 |
| `conflicting server name … ignored` | Duplicate server blocks; the wrong one wins | 1 |
| Browser "Not Secure" | Name served over HTTP, or no valid 443 block | 2, 3, 4 |
| Certificate name mismatch | Cert lacks some of the five names | 2 |
| `Gave up provisioning … KEYCLOAK` | Outage outlasted ~28 retries | 8 |

See also DEPLOYMENT.md §5 (nginx), §6 (containers → public hostnames) and the troubleshooting table in §10.

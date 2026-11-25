# Deployment architecture

## Production topology

```text
Internet ──443──▶ the server's existing nginx   (TLS, one server block for all subdomains)
                      │  proxy_pass http://127.0.0.1:8081   (Host header kept)
                      ▼
                  me-proxy   (the platform gateway, routes by Host)
        ┌────────────┼──────────────┬──────────────────────────┬─────────────┐
   app. ▼       auth. ▼   formbuilder./kc./ee. ▼
 frontend:3000   keycloak:8080     kobo-nginx:80
 /meapi/ → meapi:5000
 /guides/ → me-docs:80 (this documentation)
        medb (PostGIS)        Kobo's own Postgres, Mongo, Redis
        kobo_pipeline + ofelia (nightly)
```

## Subdomains

| Subdomain | Serves |
|---|---|
| `app.<domain>` | the app (`/`) and its API (`/meapi/`) |
| `auth.<domain>` | Keycloak: sign-in, account console, admin console (`/admin`) |
| `formbuilder.<domain>` | KoboToolbox KPI: form builder, data, sharing |
| `kc.<domain>` | OpenRosa endpoint: KoboCollect and Enketo submit here |
| `ee.<domain>` | Enketo web forms |
| `app.<domain>/guides/` | this documentation (a path of `app.`, no extra name) |

All names must exist in DNS, use https and be **the same names everywhere**: sign-in redirects, token issuers and
cookies are bound to them. Any other host is redirected to `app.`.

## Why the platform has its own gateway behind your nginx

The gateway holds the Kobo and Enketo routing and theming and the KPI login redirect. Your nginx only needs identical
server blocks that send everything to it with the `Host` header preserved.

## Containers reaching the public names

The apps talk to Keycloak by its **public https** URL (the token issuer must match exactly). Inside Docker those
names would resolve to the gateway, which only speaks http, so the production overlay maps them to the Docker host
(`extra_hosts … :host-gateway`): they reach your nginx on 443 with the real certificate. This needs nginx listening
on **all interfaces**, a valid certificate, and the firewall allowing the Docker bridge ranges to reach 443.

## Compose projects

| Project | Contents | Started by |
|---|---|---|
| platform (`iita-me-platform`) | medb, Keycloak, API, frontend, gateway, pipeline, scheduler, docs | `docker compose up -d` |
| `kobobe` | Kobo's Postgres, Mongo, Redis | `./kobo/kobo.sh up` |
| `kobofe` | KPI, workers, Enketo, Kobo's nginx | `./kobo/kobo.sh up` |

`COMPOSE_PROJECT_NAME` is pinned so the network Kobo joins keeps its name. The production overlay is enabled with
`COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml` in `.env`.

## Sizing

Linux x86-64 (the PostGIS and Enketo images are amd64 only), **16 GB RAM** (KoboToolbox alone wants 8 GB), 4+ vCPU,
100 GB+ disk. Docker Engine 24+ with Compose v2.24+.

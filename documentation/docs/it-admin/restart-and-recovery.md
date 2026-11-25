# Restarting and recovering

## Restart one service

| Service | Command |
|---|---|
| API | `docker compose restart meapi` |
| Frontend | `docker compose restart frontend` |
| Keycloak | `docker compose restart keycloak` (themes reload) |
| Gateway, after editing `nginx/templates` | `docker compose up -d --force-recreate nginx` |
| Documentation | `docker compose up -d --build docs` |
| Pipeline container | `docker compose restart kobo_pipeline` |
| KoboToolbox service | `./kobo/kobo.sh restart kpi` (also `enketo_express`, `nginx`) |

## Restart everything

```sh
docker compose down            # data stays in the volumes
docker compose up -d
./kobo/kobo.sh up              # KoboToolbox after the platform
```

Compose handles the start order. After a server reboot, containers marked `restart: unless-stopped` come back by
themselves; confirm with `docker compose ps` and `./kobo/kobo.sh ps`.

!!! warning "Order matters for Kobo"
    Start the **platform first** (it owns the network Kobo joins), then Kobo. If Kobo hostnames give 502, Kobo is not
    up yet.

## Common recoveries

| Situation | Recovery |
|---|---|
| A service is crash-looping | `docker compose logs --tail=200 <service>`; fix the setting; `docker compose up -d` |
| Keycloak: "Failed to find LOGIN theme" after a `git pull` | the theme bind-mount is stale: `docker compose up -d --force-recreate keycloak` |
| Config changed but nothing happens | `docker compose up -d` (recreates only changed services); `docker compose config` shows the merged result |
| The super admin was deleted | start once with `APP_BOOTSTRAP_FORCE=true` in `backend/.env`, then unset it |
| Locked out by single sign-on | set `IDP_DEFAULT=false` and apply, or `configure_sso.py remove <alias>`; or use KPI's break-glass login `…/accounts/login/?local=1` |
| A user's setup is stuck | the Users page → **retry** on the failed task; fix the cause (Keycloak/Kobo reachability) |
| Corrupted or lost database | restore from backup ([Backups](backups.md)) into a fresh `medb`, start the stack, sign in |
| Bad release | [roll back](updating.md#roll-back) |

## Planned downtime checklist

1. Announce; stop the nightly pipeline if long (`docker compose stop ofelia`).
2. Take a database backup.
3. Make the change; `docker compose up -d`.
4. Check `ps`, the health URLs and a sign-in; start `ofelia` again.

#!/usr/bin/env bash
# Runs KoboToolbox (the me_data kobo-docker submodule) next to the platform, as two Compose
# projects named like kobo-install's: kobobe (postgres, mongo, redis) and kobofe (KPI, workers,
# Enketo, nginx). The platform's gateway serves it at forms./kc./ee.<BASE_DOMAIN>.
#
#   ./kobo/kobo.sh generate         (re)generate kobo-env/ from .env (keeps existing secrets)
#   ./kobo/kobo.sh build-theme      build the Amilen-themed KPI image (kobo/theme/kpi), then `up`
#   ./kobo/kobo.sh up               start (generates kobo-env/ first if missing)
#   ./kobo/kobo.sh down | ps | pull | restart
#   ./kobo/kobo.sh logs [service]   follow the front end's logs (e.g. kpi, enketo_express)
#   ./kobo/kobo.sh fe|be <compose args>   any docker compose command on one project
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KD="$ROOT/me_data"
cd "$ROOT"

be() {
  docker compose -p kobobe --project-directory "$KD" --env-file "$ROOT/.env" \
    -f "$KD/docker-compose.backend.yml" -f "$KD/docker-compose.backend.override.yml" "$@"
}
fe() {
  # production (PUBLIC_SCHEME=https): the containers reach the public hostnames through the host's nginx
  local prod=()
  if grep -qE '^PUBLIC_SCHEME=https' "$ROOT/.env" 2>/dev/null; then
    prod=(-f "$ROOT/kobo/docker-compose.frontend.prod.yml")
  fi
  docker compose -p kobofe --project-directory "$KD" --env-file "$ROOT/.env" \
    -f "$KD/docker-compose.frontend.yml" -f "$KD/docker-compose.frontend.override.yml" \
    -f "$ROOT/kobo/docker-compose.frontend.iita.yml" ${prod[@]+"${prod[@]}"} "$@"
}

require_setup() {
  [ -f "$KD/docker-compose.frontend.yml" ] || {
    echo "me_data is empty: run 'git submodule update --init me_data'" >&2; exit 1; }
  [ -f "$ROOT/kobo-env/envfiles/django.txt" ] || python3 "$ROOT/kobo/generate-env.py"
}

cmd="${1:-help}"
shift || true
KPI_IMAGE="${KPI_IMAGE:-iita-me/kpi:2.026.37-iita}"
build_theme() {
  docker build -f "$ROOT/kobo/theme/kpi/Dockerfile" -t "$KPI_IMAGE" "$ROOT/kobo/theme"
}

case "$cmd" in
  generate) python3 "$ROOT/kobo/generate-env.py" ;;
  build-theme) build_theme ;;
  up)
    require_setup
    # the themed KPI image is built locally (or pulled from a registry when KPI_IMAGE names one)
    docker image inspect "$KPI_IMAGE" >/dev/null 2>&1 || docker pull "$KPI_IMAGE" 2>/dev/null || build_theme
    network="${ME_DOCKER_NETWORK:-iita-me-platform_me-network}"
    docker network inspect "$network" >/dev/null 2>&1 || {
      echo "Network $network not found: start the platform first (docker compose up -d)" >&2; exit 1; }
    be up -d
    fe up -d
    ;;
  down) fe down; be down ;;
  restart) fe restart "$@" ;;
  pull) require_setup; be pull; fe pull ;;
  ps) be ps; fe ps ;;
  logs) fe logs -f --tail=100 "$@" ;;
  fe) fe "$@" ;;
  be) be "$@" ;;
  *) sed -n '2,12p' "$0"; exit 1 ;;
esac

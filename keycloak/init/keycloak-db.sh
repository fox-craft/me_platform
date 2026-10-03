#!/bin/sh
# Creates Keycloak's login and database in medb when missing (idempotent).
set -eu
export PGHOST=medb PGUSER="$POSTGRES_USER" PGPASSWORD="$POSTGRES_PASSWORD" PGDATABASE="$POSTGRES_DB"

if [ "$(psql -tAc "SELECT 1 FROM pg_roles WHERE rolname = '$KC_DB_USERNAME'")" != "1" ]; then
  psql -v ON_ERROR_STOP=1 -c "CREATE ROLE \"$KC_DB_USERNAME\" LOGIN PASSWORD '$KC_DB_PASSWORD'"
  echo "Created role $KC_DB_USERNAME"
fi
if [ "$(psql -tAc "SELECT 1 FROM pg_database WHERE datname = 'keycloak'")" != "1" ]; then
  psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE keycloak OWNER \"$KC_DB_USERNAME\""
  echo "Created database keycloak"
fi
echo "Keycloak database ready"

#!/usr/bin/env bash
# Run a script of the SSV package with the variables from kobo_upload_lib/.env.
#   ./run.sh check_server.py
#   ./run.sh library/load_library_version.py load 1.2.0 --dry-run
#   ./run.sh --as manager <script> ...      uses KOBO_MANAGER_TOKEN as KOBO_TOKEN (to create/deploy forms as a Data Manager)
# Uses .venv's Python when present. The variables exist only for this command. Run it from kobo_upload_lib/; the
# scripts find the vocabulary, forms and data folders by themselves (paths in the README are relative to it).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$here/.env" ] || { echo "missing $here/.env" >&2; exit 1; }
set -a; . "$here/.env"; set +a
if [ "${1:-}" = "--as" ]; then
  case "${2:-}" in
    manager) : "${KOBO_MANAGER_TOKEN:?KOBO_MANAGER_TOKEN is not set in .env}"; export KOBO_TOKEN="$KOBO_MANAGER_TOKEN" ;;
    owner) ;;
    *) echo "usage: run.sh [--as manager|owner] script.py [args]" >&2; exit 2 ;;
  esac
  shift 2
fi
py="$here/.venv/bin/python"; [ -x "$py" ] || py=python3
exec "$py" "$@"

#!/usr/bin/env bash
# Run a kobo_ingest script with the variables from kobo_ingest/.env.
#   ./run.sh check_server.py
#   ./run.sh 1-vocabulary-v1.3/library/load_library_version.py load 1.3 --only PRG
# Uses .venv's Python when present. Variables exist only for this command.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
[ -f "$here/.env" ] || { echo "missing $here/.env" >&2; exit 1; }
set -a; . "$here/.env"; set +a
py="$here/.venv/bin/python"; [ -x "$py" ] || py=python3
exec "$py" "$@"

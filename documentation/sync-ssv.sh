#!/usr/bin/env bash
# Copy the generated SSV documentation (PDFs, plain HTML, the offline training site) into the site's sources, as the
# Docker build does. Run once before `zensical serve` / `zensical build`.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
src="$here/../docs/SSV-v1.4-Documentation"
dst="$here/docs/assets/ssv"
rm -rf "$dst"; mkdir -p "$dst"
cp -R "$src"/. "$dst"/
echo "copied $(du -sh "$dst" | cut -f1) to documentation/docs/assets/ssv"

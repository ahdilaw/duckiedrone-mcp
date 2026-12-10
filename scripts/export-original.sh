#!/usr/bin/env bash
# Copy only named source files, not credentials, tunnel profiles, logs or binaries.
set -euo pipefail
umask 077
SRC=${1:-$HOME/drone-agent}
OUT=$(mktemp -d "$HOME/duckiedrone-mcp-review.XXXXXX")
for f in drone_mcp.py drone_tools.py execute.py mcp_pilot.py pilot.py claude_mcp.py requirements.txt; do
    if [[ -f "$SRC/$f" ]]; then cp -- "$SRC/$f" "$OUT/"; else echo "Missing: $f"; fi
done
# Names and sizes only. No raw environment, token or config dumps.
ls -lah "$OUT"
tar -czf "$OUT.tar.gz" -C "$OUT" .
echo "Private review archive: $OUT.tar.gz"
echo 'Inspect for hardcoded keys before sharing. Do not publish this archive as-is.'

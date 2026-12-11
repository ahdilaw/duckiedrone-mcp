#!/usr/bin/env bash
# Expose the LIVE drone MCP server to the ChatGPT UI through OpenAI's Secure MCP Tunnel (no public port).
# Before running, in THIS terminal (never paste keys into chats or commit them):
#   export CONTROL_PLANE_API_KEY=...      # Platform runtime key (Tunnels: Read + Use)
#   export CONTROL_PLANE_TUNNEL_ID=tunnel_...   # from platform.openai.com/settings/organization/tunnels
# Keep this running during the demo. Ctrl+C stops ChatGPT's access. Only ONE copy per tunnel ID.
set -e
: "${CONTROL_PLANE_API_KEY:?export CONTROL_PLANE_API_KEY first}"
: "${CONTROL_PLANE_TUNNEL_ID:?export CONTROL_PLANE_TUNNEL_ID first}"
D="$(cd "$(dirname "$0")" && pwd)"; P=duckiedrone-live
tunnel-client init --profile $P --tunnel-id "$CONTROL_PLANE_TUNNEL_ID" --mcp-command "$D/mcp-stdio.sh" --force >/dev/null
tunnel-client doctor --profile $P --explain || { echo "doctor failed: check key permissions / tunnel id"; exit 1; }
echo "Tunnel starting. Health: curl -fsS http://127.0.0.1:8080/readyz"
exec tunnel-client run --profile $P

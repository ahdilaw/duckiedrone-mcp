#!/usr/bin/env bash
# stdio launcher for the LIVE drone MCP server (used by OpenAI tunnel-client for ChatGPT).
export DUCKIE_MCP_BACKEND=docker DUCKIE_ROBOT=${DUCKIE_ROBOT:-drone} DUCKIE_MCP_LIVE_SIM=1
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"   # docker CLI
unset CONTROL_PLANE_API_KEY OPENAI_API_KEY OPENAI_ADMIN_KEY   # server never needs tunnel credentials
D="$(cd "$(dirname "$0")/.." && pwd)"
exec "$D/.venv/bin/python" "$D/drone_mcp.py"

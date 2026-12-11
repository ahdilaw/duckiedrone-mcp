#!/usr/bin/env bash
# Direct (no LLM) square loop for B-roll / smoke test. Arms, flies, disarms.
cd "$(dirname "$0")/.." || exit 1
mac/arm.sh || exit 1
DUCKIE_ROBOT=${DUCKIE_ROBOT:-drone} .venv/bin/python -c "import drone_mcp; print(drone_mcp._locked(drone_mcp._docker_worker, ['takeoff','nudge_forward','nudge_right','nudge_back','nudge_left','land']))" 2>&1 | grep -v WARN
sleep 8; mac/kill.sh disarm

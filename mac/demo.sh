#!/usr/bin/env bash
# One-command demo: preflight checks -> PX4 reset -> wait for you to start recording -> arm -> Claude.
# You only: start screen recording, press Enter, type your prompt, watch. Quit Claude (Ctrl+C twice) when done.
cd "$(dirname "$0")/.." || exit 1
B=$'\e[1m'; G=$'\e[32m'; R=$'\e[31m'; N=$'\e[0m'
say(){ echo "${B}==>${N} $*"; }
say "Checking simulator..."
docker ps --filter name=dts-matrix-engine --format '{{.Status}}' | grep -q healthy || { echo "${R}Engine not running.${N} Run: mac/restart-sim.sh, wait for the map, then rerun mac/demo.sh"; exit 1; }
pgrep -f "duckiematrix.app/Contents/MacOS" >/dev/null || { echo "${R}Renderer not open.${N} Run: mac/restart-sim.sh, wait for the map, then rerun mac/demo.sh"; exit 1; }
docker exec dts-virtual-drone docker ps --format '{{.Names}}' | grep -q mcp-pid-controller || { say "Starting controller nodes..."; mac/start-nodes.sh; sleep 15; }
say "Resetting PX4 (about 40 s)..."
mac/reset-px4.sh || exit 1
echo
echo "${G}${B}READY.${N} 1) Start screen recording (Cmd+Shift+5), renderer + this terminal visible."
echo "        2) Press Enter. The drone arms and Claude opens. You have 60 s to send your prompt."
echo "        Suggested prompt:  ${B}Take off, fly a big square loop, and land where you started.${N}"
read -r
mac/arm.sh || { echo "${R}Arming failed.${N} Rerun mac/demo.sh"; exit 1; }
clear
claude --mcp-config .mcp.json --strict-mcp-config --allowedTools "mcp__duckiedrone__execute_mission"
say "Claude closed. Disarming..."
mac/kill.sh disarm >/dev/null 2>&1; mac/status.sh

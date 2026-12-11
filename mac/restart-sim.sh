#!/usr/bin/env bash
# Restart ONLY the Duckiematrix engine + renderer (e.g. renderer stuck at "Join network",
# or engine OOM-killed). Does not touch the virtual drone. Follow with mac/reset-px4.sh.
set -u
pkill -f "duckiematrix.app/Contents/MacOS/Duckiematrix"; pkill -f "main.py matrix run"
pkill -INT -f "matrix engine run"; sleep 8; docker rm -f dts-matrix-engine >/dev/null 2>&1
LOG=${TMPDIR:-/tmp}/duckiematrix; mkdir -p "$LOG"
(cd ~ && nohup dts matrix engine run --embedded --map sandbox_drone > "$LOG/engine.log" 2>&1 &)
S=$SECONDS; until docker ps --filter name=dts-matrix-engine --format '{{.Status}}' | grep -q healthy || [ $((SECONDS-S)) -gt 120 ]; do sleep 3; done
docker ps --filter name=dts-matrix-engine --format 'engine: {{.Status}}'
# Default: NO frame-rate cap (the clean flights on 2026-12-10 ran uncapped). Set DUCKIE_RENDER_FPS=30 to cap.
FPS_ARGS=(); [ -n "${DUCKIE_RENDER_FPS:-}" ] && FPS_ARGS=(--target-frame-rate "$DUCKIE_RENDER_FPS")
(cd ~ && nohup dts matrix run --no-tutorial ${FPS_ARGS[@]+"${FPS_ARGS[@]}"} > "$LOG/renderer.log" 2>&1 &)
echo "Renderer launching. Wait until the map is visible, then run: mac/reset-px4.sh"

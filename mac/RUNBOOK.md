# Running duckiedrone-mcp locally on macOS (Apple Silicon)

This runbook flies the Duckiedrone MCP demo on a laptop using the Duckietown `dts` virtual drone instead of the Oscar/Apptainer stack. Every fix that worked on 2026-12-10 is listed here as a step or a script. The simulator is **simulation only**: a human operator arms the drone and supervises every flight.

## 0. One-time setup

```bash
cd ~/Desktop/llm-drone/duckiedrone-mcp
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

You also need these already in place:
- Docker/OrbStack.
- `dts` (profile `ente`).
- A virtual drone named `drone`, created once with `dts duckiebot virtual create -t duckiedrone -c DD24 drone` and started with `dts duckiebot virtual start drone`.

Code changes made for the Mac (originals are saved as `drone_mcp.py.orig` and `drone_tools.py.orig`):
- `drone_mcp.py` has a `DUCKIE_MCP_BACKEND=docker` path. It runs `execute.py` with `docker exec` inside the controller container on the virtual drone, instead of `apptainer exec` and GNU `timeout`.
- `drone_tools.py` reads the robot name from `DUCKIE_ROBOT`. The default is still `vdi`; here it is `drone`.
- `.mcp.json` registers the server for Claude Code with `DUCKIE_MCP_BACKEND=docker`, `DUCKIE_ROBOT=drone` and `DUCKIE_MCP_LIVE_SIM=1`.

## 1. Free memory first

On a 16 GB Mac this is the cause of most failures.

The simulator needs about 13 GB: the Docker VM about 7 GB, OrbStack about 4.7 GB and the renderer about 1.4 GB. If the Mac swaps, the simulator freezes for 0.3–1.3 s. That freeze trips the height failsafe and breaks the PX4 lockstep link.

- **Quit before flying:** Roblox (including the menu bar item), ChatGPT/Codex, VS Code and Chrome.
- **Check that swapping has stopped:** in `vm_stat`, `Swapouts` should not increase over 10 s.
- **Stop unused containers on the drone.** The Docker VM was OOM-killed with them running. Bring any of them back with `docker start` when needed.
  ```bash
  docker exec dts-virtual-drone docker stop dts-run-dd-sensors-tof ros2-tof-front ros2-tof-left ros2-tof-right ros2-tof-top \
    driver-tof-front driver-tof-left driver-tof-right driver-tof-top ros2-px4-calibration ros2-rosbridge-websocket portainer wifi-access-point
  docker stop dts-virtual-duckbert   # other virtual robot, if present
  ```

## 2. Start the simulator

Engine and renderer:
```bash
mac/restart-sim.sh        # restarts ONLY the engine and renderer; wait for the map to appear
```

## 3. Start the controller nodes

These are the altitude, optical-flow and Auto Hover PID controller nodes. They come from the official `dt-ros2-core` image and run on the virtual drone.
```bash
mac/start-nodes.sh
```
The script mounts the calibration data with `-v /data:/data`; without it, optical flow crashes. It also applies **sim-only demo tuning**, mounted read-only over the image files; never use this tuning on real hardware:
- Height-stale failsafe: 0.3 s → 1.0 s.
- Nudge size: about 1 m per move, at 0.3 m/s. This is conservative: 3 m moves at 0.6 m/s flew far out of view and failed more often.
- Tilt cap: 5° → 6°.
- Height PID and hover thrust: left at the image's stock values (kp 0.15, ki 0.01, kd 0.30, hover 0.70). Custom gains caused vertical hopping.
- `execute.py` waits 4 s more after takeoff (`DUCKIE_TAKEOFF_EXTRA`, default 4), so the first move starts at hover height instead of mid-climb. This was the main cause of the hops.

Set `DUCKIE_STOCK=1` to run the unmodified controller instead.

zsh pitfall: in zsh, `$VAR:ro` means "strip the extension", so a `-v src:$F:ro` mount silently goes to the wrong path. Write `${F}:ro`, or run the command under bash.

## 4. Connect PX4 to the simulator

Run this before every recording take:
```bash
mac/reset-px4.sh          # prints "PX4 READY" or tells you what to do next
```

The script runs these steps in order:
1. Disarms the drone.
2. Re-attaches it to the engine with `dts matrix attach -e <Mac IP> drone map_0/vehicle_0`. On macOS the `-e` is required, because dts otherwise calls the Linux-only `ip` command and crashes.
3. Restarts `mavlink-proxy`.
4. Restarts `dt-px4`.
5. Waits for PX4 to report "Ready for takeoff".
6. Sets `COM_DISARM_PRFLT` to 60 s (sim only), so the LLM has time to respond between arming and takeoff.

Run it again whenever:
- arming is denied;
- takeoff says "not armed in OFFBOARD" or "already armed";
- the PX4 log shows `BARO/MAG STALE` or `ekf2 missing data`.

If it still isn't ready, run `mac/restart-sim.sh` and then `mac/reset-px4.sh` again.

## 5. Fly

- **Smoke test, no LLM:** `mac/fly-loop.sh` flies takeoff → forward → right → back → left → land.
- **AI demo:**
  1. In Terminal 1, run `claude` in `duckiedrone-mcp` and approve the `duckiedrone` server.
  2. Ask: *"Take off, fly a small square loop, and land where you started."*
  3. When Claude asks to approve `execute_mission`, run `mac/arm.sh` in Terminal 2, then approve straight away. PX4 disarms itself if takeoff doesn't follow quickly.
  4. After it lands, run `mac/kill.sh disarm`.

**Natural-language demo, tested and working (2026-12-10):**
```bash
mac/reset-px4.sh && mac/arm.sh && claude -p "Take off, fly a big square loop, and land where you started." \
  --mcp-config .mcp.json --strict-mcp-config --allowedTools "mcp__duckiedrone__execute_mission"
```
The model chose takeoff, forward ×2, right ×2, back ×2, left ×2, land. All of them were accepted, and the drone landed cleanly.

## Operator scripts (`mac/`)

| Script | Purpose |
|---|---|
| `status.sh` | PX4 connected/armed/mode and current height |
| `arm.sh` | OFFBOARD + arm. Operator only; the LLM cannot arm. |
| `kill.sh [land\|disarm\|kill]` | Land (default), disarm, or cut the motors |
| `reset-px4.sh` | Re-attach + restart bridge and PX4 (step 4) |
| `restart-sim.sh` | Restart engine + renderer only (step 2) |
| `start-nodes.sh` | Start the three controller containers (step 3) |
| `fly-loop.sh` | Direct square-loop smoke test |
| `ros.sh '<cmd>'` | Run a ROS 2 command on the drone |

## Known limitations

- Moves use fixed timing, not measured completion. Because the laptop sim is slow, steps can start before the previous one finishes; heights varied from about 0.35 to 0.8 m around the 0.6 m target.
- With the tuning above (about 1 m moves, stock height gains, 4 s post-takeoff wait), the square flew cleanly with height held at 0.56-0.60 m (2026-12-10). The renderer's 30 fps cap was not the cause of failures. Random sim freezes of more than 1 s are; shorter and smaller flights are hit less often. Without it, roughly 2 in 3 short runs were clean. Run `reset-px4.sh` before each take and record several takes.
- The PX4 link tends to drop after a run (lockstep timing). `reset-px4.sh` recovers it.

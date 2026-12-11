# Duckiedrone MCP

**Natural-language mission control for a virtual Duckiedrone, built on Model Context Protocol (MCP), ROS 2, and the existing Duckietown Auto Hover controller.**

> **Experimental release candidate · Simulation only.** This repository reconstructs the interface demonstrated in December 2026. The original deployment accepted ChatGPT takeoff requests and returned real controller rejections, but did not demonstrate reliable autonomous hovering or a completed figure-eight. This reconstructed package has not been tested against a running simulator or remote AI client. Do not use it on physical aircraft.

## Overview

Instead of generating motor commands or replacing the flight controller, a language model translates a natural-language instruction into a sequence of existing, discrete flight primitives. MCP exposes these primitives as a single typed tool. The existing ROS 2 controller remains responsible for stabilization, limits and flight-state checks.

For example, an operator might ask:

> Take off, rise by one step, then land.

The model can propose the following mission (not a guarantee that it is safe or feasible in the current flight state):

```json
{"actions": ["takeoff", "nudge_up", "land"]}
```

The operator reviews the mission before execution. The server validates its shape and dispatches each action in order. A controller rejection aborts the rest of the sequence. No automatic arming, emergency motor stop or arbitrary ROS commands are exposed to the model.

## Architecture

```mermaid
flowchart TD
    A[AI client: ChatGPT, Gemini API or MCP-compatible client] --> B[MCP transport]
    B --> C[execute_mission: validation and mission lock]
    C --> D[Apptainer ROS 2 worker]
    D --> E[Auto Hover Trigger services]
    E --> F[Existing PID and optical flow controllers]
    F --> G[PX4 SITL and Duckiematrix]
    E --> D
    D --> C
    C --> B
    B --> A
```

The language model is a high-level planner, not a real-time control loop. The MCP server does not generate attitude, velocity or motor setpoints. The worker waits for the controller's reported settling interval before sending another movement; this is open-loop timing, not measured completion. The system does not expose live camera imagery, position, telemetry or a flight-state query to the model.

## What works, and what does not

| Capability | Status |
| --- | --- |
| ChatGPT native MCP tool calls via Secure MCP Tunnel | Demonstrated on the original Oscar deployment |
| Gemini API function calling via a local MCP stdio client | Demonstrated on the original deployment |
| Controller acceptance of a 0.6 m takeoff request | Observed in original tool responses |
| Controller rejection of movement when not hovering | Observed repeatedly |
| Stable hover and completed multi-step maneuvers | Not established |
| Claude.ai and Gemini browser custom connectors | Setup route documented; not demonstrated |
| This reconstructed release candidate | Six offline unit tests passed; MCP integration and live simulation untested |

A related project, **duckiedrone-hpc**, packages the virtual robot stack for Docker-free HPC deployment. This repository is the high-level MCP layer, not the simulator itself. Use the companion repository to provision Apptainer images and the dashboard, or an equivalent isolated virtual stack with the same service contract.

## Repository layout

```text
duckiedrone-mcp/
├── README.md
├── LICENSE.md
├── CHANGELOG.md
├── requirements.txt
├── requirements-gemini.txt
├── mission.py                # Action schema and ordering checks
├── drone_mcp.py              # MCP stdio server and process launcher
├── drone_tools.py            # ROS 2 Trigger client
├── execute.py                # Sequential ROS worker
├── http_demo.py              # Loopback HTTP dry-run server (no actuation)
├── clients/
│   ├── gemini.py             # Interactive Gemini API → MCP client
│   └── stdio-smoke.py        # Local protocol smoke test
├── docs/
│   ├── chatgpt.md
│   ├── browser-clients.md
│   ├── gemini-api.md
│   ├── architecture.md
│   └── troubleshooting.md
├── examples/missions.json
├── scripts/export-original.sh
└── tests/test_mission.py
```

## 1. Prerequisites

- Python 3.11 on a Linux host. The original setup used Brown University's Oscar cluster and Python 3.11.
- Apptainer and GNU `timeout` for live simulation. The host does not need ROS installed.
- A running, isolated **virtual** Duckiedrone with ROS 2 Jazzy, `rmw_zenoh_cpp`, PX4 SITL, Auto Hover, and the `/vdi/pid_controller_node/*` Trigger services.
- `dt-ros2-core.sif`, with the ROS and workspace setup scripts `/opt/ros/jazzy/setup.bash` and `/code/install/setup.bash`.
- Local access to the simulator dashboard, renderer, and emergency controls. No real robot may be reachable through the ROS graph. Keep a human operator present.

The dry-run server and offline tests do not require the simulator. The ROS worker obtains `rclpy` and `std_srvs` from the container rather than pip.

## 2. Install and test (no flight)

Clone your copy of the repository, then from its root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python clients/stdio-smoke.py
```

The smoke test starts a stdio MCP session, lists tools, validates a dry-run mission, and checks that invalid action ordering is rejected. It forces dry-run regardless of the shell environment.

To start the MCP server directly:

```bash
python drone_mcp.py
```

A stdio server waits for JSON-RPC messages. A blank terminal is normal. Connect an MCP client rather than typing plain English into the server's stdin. Keep debugging output off stdout.

## Running locally on a Mac (Docker backend)

If Duckiematrix runs on your own machine through `dts` (tested on macOS, Apple Silicon), you do not need the HPC/Apptainer path. Set `DUCKIE_MCP_BACKEND=docker` and the server runs each mission inside a ROS 2 container on the `dts` virtual robot.

- Full reproducible procedure, scripts and known pitfalls: [`mac/RUNBOOK.md`](mac/RUNBOOK.md)
- Claude Code: copy `.mcp.json.example` to `.mcp.json` and fill in your absolute paths
- ChatGPT (web): `mac/chatgpt-tunnel.sh` connects the server through OpenAI's Secure MCP Tunnel (needs your own runtime key and tunnel ID in the environment; never commit them)

`execute.py` now waits an extra 4 s after takeoff (`DUCKIE_TAKEOFF_EXTRA`, default 4) so the first move starts from a stable hover. This applies to every backend; set `DUCKIE_TAKEOFF_EXTRA=0` for the previous timing.

## 3. Prepare the virtual drone (live simulation only)

On Oscar or another compatible cluster, start the companion HPC stack inside a persistent allocation, following that repository's instructions. For the original Oscar layout:

```bash
export SIF="$HOME/scratch/duckie-sif"
~/duckie-hpc.sh health
```

For the new companion installer, `SIF` may instead be `$HOME/scratch/duckiedrone-hpc`. Both are searched by default if no explicit `SIF` is set. Run the MCP process on the same compute node as the isolated simulation. Starting on the login node while the simulator runs on another node does not automatically connect their ROS graphs.

Check the controller interface before enabling live mode:

```bash
apptainer exec --cleanenv "$SIF/dt-ros2-core.sif" bash -c '
  source /opt/ros/jazzy/setup.bash
  source /code/install/setup.bash
  export RMW_IMPLEMENTATION=rmw_zenoh_cpp
  ros2 service list -t | grep /vdi/pid_controller_node/
'
```

Confirm the simulator is disarmed, the altitude and camera/optical-flow streams are healthy, and the dashboard and renderer are visible. Use one controlling client at a time. Enable live simulation only once you have verified the isolation and are ready to supervise:

```bash
export DUCKIE_MCP_LIVE_SIM=1
```

Start or restart your local stdio client so its MCP child inherits this flag and `SIF`. This flag is an operator opt-in, **not** a proof of isolation. Do not enable it when connected to any physical drone or a shared ROS graph. Disable live mode by stopping the MCP client and unsetting the flag. Stopping the server does not land the vehicle; use the dashboard if necessary.

First test a forward nudge while the virtual drone is disarmed: the controller should reject it. Only after verifying the actual dashboard state should the operator select Auto Hover and manually arm for a single takeoff trial. Do not automatically proceed to additional actions if the drone is unstable, out of sight, or fails to hover.

## 4. Connect an AI client

| Client | Transport | Instructions |
| --- | --- | --- |
| ChatGPT | Private Secure MCP Tunnel to stdio | [ChatGPT guide](docs/chatgpt.md) |
| Gemini API | Local MCP stdio client with function calling | [Gemini API guide](docs/gemini-api.md) |
| Claude.ai | Authenticated remote HTTPS MCP endpoint | [Browser connector guide](docs/browser-clients.md) |
| Gemini web | Authenticated remote HTTPS MCP endpoint | [Browser connector guide](docs/browser-clients.md) |
| Other local MCP clients | stdio | Configure `python /absolute/path/drone_mcp.py` |

Use the default dry-run mode for first-time client testing. Keep approval prompts enabled. Never expose the live stdio process through an unauthenticated public tunnel. The included HTTP demo cannot actuate the drone.

## 5. Tool reference

### `execute_mission(actions)`

- One required ordered list of 1–12 supported action names.
- Takeoff may occur only as the first action; landing only as the final action.
- Each call runs sequentially and stops after rejection, timeout or unusable timing information.
- No retries, arming or arbitrary service names.
- The controller remains the authority on whether any action is permitted.

| Action | Intent / nominal target |
| --- | --- |
| `takeoff` | Climb to the configured hover altitude (0.6 m in the original demo) |
| `land` | Request controlled landing |
| `nudge_up` | Raise the altitude target by one step (0.10 m in original setup) |
| `nudge_down` | Lower the altitude target by one step (0.10 m) |
| `nudge_forward` | Forward body-frame movement (nominal 0.15 m) |
| `nudge_back` | Backward body-frame movement (nominal 0.15 m) |
| `nudge_left` | Left body-frame movement (nominal 0.15 m) |
| `nudge_right` | Right body-frame movement (nominal 0.15 m) |

Distances are controller configuration, not arguments to this tool. They are nominal, not guaranteed measured travel. There is no yaw, global navigation or obstacle avoidance action. The service contract is `std_srvs/srv/Trigger` at `/vdi/pid_controller_node/<action>`.

## 6. Example missions

Start in dry-run mode. See [examples/missions.json](examples/missions.json) for inputs. Only consider live execution with a stable, supervised virtual hover and an unobstructed simulator environment.

| Natural language | Proposed action list |
| --- | --- |
| Take off | `takeoff` |
| Go up one step and back down | `nudge_up`, `nudge_down` |
| Fly a small square | `nudge_forward`, `nudge_right`, `nudge_back`, `nudge_left` |
| Approximate a figure-eight | `nudge_forward`, `nudge_right`, `nudge_back`, `nudge_left`, `nudge_left`, `nudge_back`, `nudge_right`, `nudge_forward` |
| Land | `land` |

The figure-eight is two discrete square loops meeting at the starting corner, not a smooth or position-verified figure-eight. A real closed loop requires position feedback, localization and flight stabilization. If a movement is rejected, the executor also skips a queued land action; the operator must inspect the simulator and use Mission Control as appropriate. The server does not implement independent recovery or a watchdog for flight.

## 7. Original demonstration evidence

These are verbatim controller response excerpts from the December 2026 ChatGPT-connected deployment, not outputs of the reconstructed release candidate.

**Takeoff request accepted:**

```text
Executing: takeoff
{'success': True, 'message': 'climbing to 0.6 m, xy on, 8.0 s'}
```

**Subsequent mission attempt:**

```text
Executing: takeoff
{'success': True, 'message': 'climbing to 0.6 m, xy on, 8.0 s'}
Executing: nudge_forward
{'success': False, 'message': 'not hovering: nudge only in the air'}
Mission aborted.
```

These establish that native model tool calls reached the ROS controller and that its existing rejection path worked. They do not establish stable flight or completion of the requested trajectory. The simulation experienced intermittent sensor freshness issues, overshoot and failsafe descent. See [troubleshooting](docs/troubleshooting.md).

## Safety and limitations

- Simulation only; no hardware flight certification or validation.
- Manual operator arming; no LLM access to arm, kill, direct setpoints or safety overrides.
- Default dry-run. Live operation is explicitly opt-in; authorization and network isolation must be managed by the operator.
- No reliable measured completion, localization, obstacle detection or independent emergency stop.
- Timeouts and interruptions can leave a controller action in progress. Do not automatically retry.
- The advisory file lock coordinates cooperating MCP processes for one user on a filesystem supporting `flock`; it does not control the dashboard or other ROS clients.
- Keep API keys, tunnel IDs/configuration and private logs out of the repository. Rotate any credential previously shared in chat or logs.
- Do not use an unauthenticated internet-exposed server for actuation.

## Development and provenance

The release candidate is a reconstruction from the documented eight-action interface, controller code excerpts and demo responses. The final original `~/drone-agent` Python files were not included in the exported HPC archive. `scripts/export-original.sh` collects only the named source files for private comparison; inspect them for embedded keys before sharing. No production credentials, private tunnel profiles, or user-specific cluster paths are included in this release.

Before tagging a stable release: compare original files, pin tested dependency versions, run the stdio smoke test, test on a clean isolated virtual stack, validate authenticated remote integrations, document actual observed behavior, and confirm contributor licensing. Reliable hover must be solved before claiming autonomous maneuver completion.

## References

- [Duckietown](https://www.duckietown.com/)
- [Model Context Protocol Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [ROS 2 Jazzy documentation](https://docs.ros.org/en/jazzy/)
- [OpenAI Secure MCP Tunnel](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)
- [OpenAI tunnel-client](https://github.com/openai/tunnel-client)
- [Claude custom connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)
- [Gemini custom apps](https://support.google.com/gemini/answer/17209137)
- [Gemini Apps Developer Mode](https://developers.google.com/connected-apps/mcp/dev-mode)

## License

MIT is proposed for the project's original contributions, subject to contributor approval. See [LICENSE.md](LICENSE.md). Upstream projects retain their own licenses.

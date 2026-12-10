# Architecture and execution contract

The project is split between a host-side MCP server and a ROS worker inside the existing `dt-ros2-core.sif`. This keeps the model client environment separate from ROS dependencies and allows the existing Duckietown controller to retain responsibility for low-level control.

1. The AI client discovers `execute_mission` through MCP and proposes an ordered list of actions. The operator reviews the request.
2. FastMCP generates a tool schema from the Python Literal action type. `mission.validate` also checks length and action ordering explicitly.
3. With live mode enabled, the server takes a nonblocking advisory lock, starts a bounded Apptainer worker without a shell-interpolated user command, and captures its output. Dry-run bypasses the worker.
4. The worker starts a ROS node and calls `std_srvs/srv/Trigger` at a fixed `/vdi/pid_controller_node/<action>` namespace. It checks service availability and waits for the response with timeouts.
5. The controller determines whether each action is permitted. After acceptance, movement actions followed by another action wait for the reported trailing duration plus 0.5 seconds. Missing or unsupported durations abort the remainder. This does not observe the flight state.
6. The worker stops on failure, returns a nonzero status, and reports exactly what it knows. The server does not issue fallback movements or retries. The 180-second outer worker deadline bounds client execution, not the controller's actual motion.

The original takeoff controller required an armed OFFBOARD state, an armed phase, a fresh height observation, a near-floor starting height and (when automatic horizontal stabilization was enabled) fresh flow heartbeats. The original nudge service required the flying phase and a settled target. The MCP adapter does not override these checks.

The bridge is intentionally not an end-to-end feedback controller. Future research directions include a read-only state tool with timestamped telemetry, measured action completion, trajectory tracking, an independent supervisor and deterministic recovery policies. These are not implemented here.

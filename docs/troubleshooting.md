# Troubleshooting

| Symptom | Interpretation and action |
| --- | --- |
| Terminal seems idle after launching `drone_mcp.py` | stdio server is waiting for protocol messages. Use `clients/stdio-smoke.py` or an MCP client. |
| Dry-run response despite running simulator | Check that the client child inherits `DUCKIE_MCP_LIVE_SIM=1`. Keep disabled until simulation isolation is verified. |
| Image missing | Set `SIF` to the directory containing `dt-ros2-core.sif`. |
| Service unavailable | Confirm same compute node, Zenoh router, namespace, image setup scripts, and controller service list. |
| `not armed in OFFBOARD` | Controller did not confirm required state. Inspect Mission Control; never bypass or automate arming. PX4 may have auto-disarmed before takeoff. |
| `no fresh height` / `no flow heartbeats` | Sensor feedback unavailable or stale. Restore simulator camera, ToF, altitude and optical-flow streams before attempting flight. |
| `not hovering: nudge only in the air` | The controller is not in its flying phase. Stop mission attempts and inspect the simulator. |
| `busy: ...` | Existing controller timing/target check rejects the new action. Do not automatically retry. |
| Worker timeout | Outcome is unknown; a service may already have accepted an action. Inspect the dashboard and use its controls. |
| Another mission is in progress | A cooperating MCP process holds the lock. Do not remove it or start an independent control process to bypass it. |
| Remote connector can't reach server | Check product eligibility, authentication, transport and network policy. Never expose live control to the public internet to work around this. |

## Original Oscar flight problem

The original deployment had intermittent altitude/camera feedback delays. Logs reported `height stale: failsafe descent`; the controller's height freshness threshold was 0.3 seconds, and observed ROS delays sometimes exceeded it. Moving from a small allocation to a 12-core allocation did not establish reliable hover. The exact root cause was not proven. Inspect the original stack's health and logs before changing resources or controller code. Do not disable the freshness checks, increase thrust limits, or bypass flight-state protections merely to make the demo work.

```bash
# Adjust SIF to your installed simulator directory.
tail -n 50 "$SIF/logs/pid-controller.log"
tail -n 50 "$SIF/logs/px4.log"
```

Use the separate HPC repository for full startup and dashboard troubleshooting. A successful MCP response is not a flight health check.

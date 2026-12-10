# ChatGPT: private MCP tunnel

The original demonstration used OpenAI's Secure MCP Tunnel to reach a stdio server on the same Oscar compute node as the simulated drone. The tunnel uses outbound connectivity; it does not require exposing the simulator or MCP server to the internet. Account/workspace eligibility and administrator permissions may vary.

## Setup

1. Follow the [official Secure MCP Tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels) and [tunnel-client releases](https://github.com/openai/tunnel-client) to create a tunnel, download the platform-appropriate binary, verify its checksum, and obtain a scoped runtime key. Use your own organization and tunnel identifier, never somebody else's.
2. Install the Python requirements in this repository. On the compute node, set `REPO` to the absolute path of your clone and `SIF` to your image directory. Keep live mode disabled initially.

```bash
export REPO="$HOME/duckiedrone-mcp"
export SIF="$HOME/scratch/duckiedrone-hpc"
unset DUCKIE_MCP_LIVE_SIM
read -r -p 'Tunnel ID: ' TUNNEL_ID
read -r -s -p 'Runtime API key: ' CONTROL_PLANE_API_KEY; echo
export CONTROL_PLANE_API_KEY
export HEALTH_LISTEN_ADDR=127.0.0.1:8766
```

3. With `tunnel-client` available on PATH, initialize the stdio profile. Paths in this example should not contain whitespace; consult the client documentation for quoting if they do. A separate health port avoids the dashboard's port 8080.

```bash
tunnel-client init --sample sample_mcp_stdio_local \
  --profile duckiedrone --tunnel-id "$TUNNEL_ID" \
  --mcp-command "$REPO/.venv/bin/python $REPO/drone_mcp.py"
tunnel-client doctor --profile duckiedrone --explain
tunnel-client run --profile duckiedrone
```

The original profile used tunnel-client v0.0.22. Use the currently supported client and confirm its CLI help/configuration reference; the reconstructed package was not tested with it. Keep the process running on the allocated compute node. Do not commit the generated profile or runtime secret.

4. In an eligible ChatGPT workspace, create a custom MCP app/connector using its **Tunnel** transport and enter the tunnel ID. Use the current product's app creation UI and approved permissions. Keep write-action confirmations enabled. Verify `execute_mission` is discoverable.
5. In a conversation with the connector enabled, ask: `Use Duckiedrone to validate one forward nudge.` The expected reconstructed dry-run result explicitly says that no ROS commands were sent.
6. If dry-run succeeds, stop the tunnel client, establish a supervised isolated virtual simulator, set `DUCKIE_MCP_LIVE_SIM=1`, and restart the tunnel client with the same profile. Check that its spawned stdio process inherits the flag and `SIF`. Only then use a supervised disarmed nudge test, followed by separate takeoff testing if appropriate.

## Important

The tunnel authenticates access through OpenAI; it does not prove that the ROS graph is isolated, that a vehicle is safe to fly, or that a flight completed. Close the tunnel at the end of the session and revoke unnecessary credentials. Do not rely on the timeout to stop motors. Do not run independent model clients simultaneously.

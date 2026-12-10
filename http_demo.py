#!/usr/bin/env python3
"""Local HTTP schema demo. Deliberately cannot actuate the drone."""
from mcp.server.fastmcp import FastMCP
from mission import Action, validate

mcp = FastMCP('Duckiedrone (dry run)', host='127.0.0.1', port=8765,
              stateless_http=True, json_response=True)

@mcp.tool()
def execute_mission(actions: list[Action]) -> str:
    """Validate a simulated flight plan; never sends ROS commands."""
    try:
        validate(actions)
    except ValueError as exc:
        return f'Mission rejected: {exc}'
    return 'DRY RUN — no ROS commands sent. Validated mission: ' + ', '.join(actions)

if __name__ == '__main__':
    mcp.run(transport='streamable-http')

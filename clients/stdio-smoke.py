#!/usr/bin/env python3
"""Discover the MCP tool and exercise validation, never live movement."""
import asyncio
import os
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, DUCKIE_MCP_LIVE_SIM='0')
    async with stdio_client(StdioServerParameters(command=sys.executable,args=[str(root/'drone_mcp.py')],env=env)) as (r,w):
        async with ClientSession(r,w) as session:
            await session.initialize()
            listed = await session.list_tools()
            assert 'execute_mission' in [t.name for t in listed.tools]
            result = await session.call_tool('execute_mission',{'actions':['takeoff','nudge_up','land']})
            report = '\n'.join(getattr(c,'text','') for c in result.content)
            assert 'DRY RUN' in report, report
            print(report)
            result = await session.call_tool('execute_mission',{'actions':['land','nudge_up']})
            report = '\n'.join(getattr(c,'text','') for c in result.content)
            assert 'rejected' in report.lower(), report
            print(report)

if __name__ == '__main__':
    asyncio.run(main())

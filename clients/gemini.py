#!/usr/bin/env python3
"""Interactive Gemini API client using an actual MCP stdio session."""
import asyncio
import json
import os
from pathlib import Path
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import AsyncOpenAI

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ('You plan missions for an isolated simulated Duckiedrone. Use execute_mission only. '
          'Ask for clarification if a requested action is unsupported. Do not arm, kill, or bypass '
          'controller safeguards. One mission per request; do not retry rejected or timed-out actions. '
          'Service acceptance is not evidence of flight. Explain dry runs and failures accurately.')

async def main():
    key = os.environ.get('GEMINI_API_KEY')
    model = os.environ.get('GEMINI_MODEL')
    if not key or not model:
        raise SystemExit('Set GEMINI_API_KEY and GEMINI_MODEL to an available Gemini model.')
    llm = AsyncOpenAI(api_key=key, base_url='https://generativelanguage.googleapis.com/v1beta/openai/')
    env = {k:v for k,v in os.environ.items() if k not in {'GEMINI_API_KEY','OPENAI_API_KEY','CONTROL_PLANE_API_KEY','ANTHROPIC_API_KEY'}}
    async with stdio_client(StdioServerParameters(command=sys.executable, args=[str(ROOT/'drone_mcp.py')], env=env)) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            found = await session.list_tools()
            tools = [{'type':'function','function':{'name':t.name,'description':t.description or '', 'parameters':t.inputSchema}} for t in found.tools if t.name == 'execute_mission']
            if not tools:
                raise RuntimeError('MCP execute_mission not found')
            while True:
                try:
                    prompt = (await asyncio.to_thread(input, 'Gemini > ')).strip()
                except EOFError:
                    break
                if prompt in {'quit','exit'}:
                    break
                if not prompt:
                    continue
                messages = [{'role':'system','content':SYSTEM}, {'role':'user','content':prompt}]
                try:
                    response = await llm.chat.completions.create(model=model, messages=messages, tools=tools, tool_choice='auto')
                    msg = response.choices[0].message
                    calls = msg.tool_calls or []
                    if not calls:
                        print(msg.content or 'No mission proposed.')
                        continue
                    if len(calls) != 1 or calls[0].function.name != 'execute_mission':
                        print('Rejected: expected exactly one mission tool call.'); continue
                    call = calls[0]
                    args = json.loads(call.function.arguments)
                    print(json.dumps(args, indent=2))
                    approved = (await asyncio.to_thread(input,'Approve this mission? [y/N] ')).strip().lower() == 'y'
                    if not approved:
                        print('Not sent.'); continue
                    result = await session.call_tool(call.function.name, args)
                    report = '\n'.join(getattr(c,'text',str(c)) for c in result.content)
                    print(report)
                    # No second tool round: summarize without granting more action permissions.
                    messages += [{'role':'assistant','content':msg.content,'tool_calls':[{'id':call.id,'type':'function','function':{'name':call.function.name,'arguments':call.function.arguments}}]}, {'role':'tool','tool_call_id':call.id,'content':report}]
                    summary = await llm.chat.completions.create(model=model, messages=messages)
                    print(summary.choices[0].message.content or '')
                except Exception as exc:
                    print(f'Client error: {type(exc).__name__}. Check the endpoint/model and simulator; do not automatically retry.')

if __name__ == '__main__':
    asyncio.run(main())

# Claude.ai and Gemini web

Both products document remote MCP custom connectors. Unlike a local stdio client, their cloud infrastructure must reach an HTTPS MCP endpoint. The original project did not verify either web connection. Do not reuse OpenAI's private tunnel URL as a generic remote MCP endpoint.

## Local HTTP demo

This repository intentionally ships a **dry-run-only** HTTP server. It has no ROS worker or live execution path, even if the live environment flag is set.

```bash
source .venv/bin/activate
python http_demo.py
```

The local Streamable HTTP endpoint is `http://127.0.0.1:8765/mcp`. Use a local compatible MCP inspector/client for initial testing. To test browser connectors, deploy it behind an institution-approved, access-controlled HTTPS gateway with supported authentication. Consult the relevant provider and MCP documentation. A loopback address cannot be reached directly by a cloud client; a random secret URL alone is not authentication. Do not expose your actual simulator or other cluster ports.

## Claude.ai

1. In an eligible account, open **Customize → Connectors → Add custom connector** (the exact UI may vary).
2. Enter the authenticated HTTPS MCP server URL, including its `/mcp` path.
3. Configure the supported sign-in mechanism; complete authorization and verify that `execute_mission` appears.
4. Ask Claude to validate a single forward nudge. Confirm the response identifies itself as a dry run.

Official guide: https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp

## Gemini web

1. Open https://gemini.google.com/devmode in an eligible account, or navigate to Gemini's custom apps settings.
2. Create or connect a custom MCP app and enter the authorized HTTPS server URL. Follow the provider's authentication and account requirements.
3. Inspect the discovered tool schema in Developer Mode and validate a dry-run request. Do not infer flight from a successful schema or tool call.

Official guides: https://support.google.com/gemini/answer/17209137 and https://developers.google.com/connected-apps/mcp/dev-mode

## Remote live control is deliberately not implemented here

A browser-accessible live flight endpoint would require tested authentication and authorization, operator confirmation, isolation of the simulated vehicle, a shared concurrency policy, independent emergency controls, and an approved deployment. Do not simply change the HTTP demo to call the live worker or use a public unauthenticated tunnel. For now use the private ChatGPT stdio tunnel or local Gemini API client for supervised live simulation.

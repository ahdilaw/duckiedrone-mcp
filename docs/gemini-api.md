# Gemini API: local MCP client

The original project demonstrated a local Gemini function-calling client backed by the MCP stdio server. This repository includes a reconstructed client that discovers the MCP tool schema and passes it to the Gemini API through its OpenAI-compatible endpoint. The AI client runs locally; an internet-facing MCP server is not necessary.

## Install

```bash
source .venv/bin/activate
python -m pip install -r requirements-gemini.txt
read -r -s -p 'Gemini API key: ' GEMINI_API_KEY; echo
export GEMINI_API_KEY
read -r -p 'Available Gemini model ID: ' GEMINI_MODEL
export GEMINI_MODEL
unset DUCKIE_MCP_LIVE_SIM
python clients/gemini.py
```

Select a model currently available to your account that supports function calling on the compatibility endpoint. Model availability, naming, authentication and quota are provider-dependent. The exact original model selection was not recovered as a source file.

Prompt the client with `Plan a small square using Duckiedrone`. The client prints the proposed arguments and asks for approval. If approved it invokes the MCP tool once, prints the raw response, and asks the model to summarize without enabling further tool calls. Type `exit` to leave. Dry-run is the default. After a successful dry-run, follow the README's supervised simulator setup and explicitly enable live mode in the environment before starting the client again.

The model is not a controller. It has no telemetry, and the tool response must not be interpreted as proof of motion. Do not automatically retry an uncertain action.

Provider references: [Gemini API OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai) and [function calling](https://ai.google.dev/gemini-api/docs/function-calling).

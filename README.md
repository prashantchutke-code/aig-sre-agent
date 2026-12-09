# AI Gateway SRE agent (demo)

A small PostgreSQL health agent that runs on **Aiven Runtime** and calls models through **Aiven AI Gateway**.

You ask a question in plain English. The agent picks read-only database checks (connections, slow queries, biggest tables, cache hit ratio), runs them against your Aiven for PostgreSQL service, and answers with a health status and one recommended action.

```
curl  ->  Agent on Aiven Runtime  ->  AI Gateway (https://ai.aiven.io/v1)  ->  open-weight model
                  |
                  +--> Aiven for PostgreSQL (read-only queries, inside your project)
```

## Files

| File | Purpose |
|---|---|
| `app.py` | FastAPI app with the tool-calling loop (`/ask`, `/healthz`) |
| `tools.py` | Read-only PostgreSQL checks and their tool schemas |
| `Dockerfile` | Container build used by Aiven Runtime (port 8080) |
| `requirements.txt` | Python dependencies |

## Configuration

| Variable | Type | Required | Description |
|---|---|---|---|
| `AIG_API_KEY` | Secret | Yes | AI Gateway API key (Console > AI Gateway > API keys) |
| `AIG_MODEL` | Variable | No | Model id from the Console model list. Default: `aiven-model` (the Aiven router) |
| `AIG_BASE_URL` | Variable | No | Default: `https://ai.aiven.io/v1` |
| `DATABASE_URL` | Injected | Yes | PostgreSQL connection URI, set by the Runtime service integration |

Never commit the API key. Set it as a **Secret** in Runtime.

## Deploy on Aiven Runtime

1. In the Aiven Console, open your project and go to **AI Gateway** > **API keys** > **Create key**. Copy the key; it is shown once. You need the `project:ai_gateway_keys:write` permission, or a project admin/manager role.
2. Go to **Runtime** > **Deploy application**, connect GitHub, and select this repository and the `main` branch.
3. Connect your Aiven for PostgreSQL service to the application and set the environment variable name to `DATABASE_URL`.
4. Open the application > **Overview** > **Environment variables** > **Edit**:
   - **Secrets** tab: add `AIG_API_KEY`.
   - **Variables** tab: add `AIG_MODEL` (optional).
   - Click **Save**. Runtime redeploys automatically.

## Try it

```bash
# Health check: shows the configured model and gateway URL
curl https://<your-app-url>/healthz

# Ask the agent
curl -s https://<your-app-url>/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Is my database healthy? Check connections, slow queries and cache hit ratio."}'
```

The response contains:
- `answer`: the agent's summary
- `trace`: which tools the model called, and with what arguments
- `usage`: token counts for the final model call
- `model`: the model that answered

## Switch models

Change `AIG_MODEL` under Runtime > Environment variables, save, and wait for the redeploy. No code changes are needed. Use `aiven-model` for the Aiven router. To see which models your key can use, open Console > AI Gateway > **Models**.

Pick a chat model that supports tool (function) calling. Embedding and decision models will not work.

## View usage and cost

Console > **AI Gateway** > **Overview** shows total requests and spend. Open **API keys** and click your key to see per-key metrics.

## Run locally

```bash
pip install -r requirements.txt
export AIG_API_KEY=...                 # your gateway key
export AIG_MODEL=<model id>
export DATABASE_URL="postgres://..."   # your service URI
uvicorn app:app --port 8080
```

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `500 AIG_API_KEY not set` | Secret missing or the app has not redeployed yet |
| `401` from the gateway | Key revoked, expired, or copied incorrectly |
| `trace` is empty and the answer has no data | The chosen model does not support tool calling; try another model |
| Tool errors in the model's reply | `DATABASE_URL` not set or the service is not connected to the app |
| `400 Unrecognized request argument: store` | A client is sending `store`; this app does not, but some OpenAI clients do |
| `500 agent exceeded MAX_STEPS` | The model kept calling tools; try a different model or simplify the question |

## Notes

- This is a demo, not production code. `/ask` has no authentication, so do not expose it publicly with a real database behind it.
- The tools only run read-only queries.
- AI Gateway is in early availability and Runtime availability may vary by account. Check the Aiven docs for current status.

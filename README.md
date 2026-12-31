# MitraMesh

> AI-first personal companion for Telegram — memory, vision, voice, and a custom Cloudflare MCP image library.

MitraMesh is the repository and product name. The Render Blueprint still uses the legacy web service name `Telegram-Bot`; leave that name unchanged so deploys keep targeting the existing service.

## Cloudflare MCP image layer

The bot uses the owner's custom Cloudflare MCP server as the remote image/data layer.

- Layered memory facade with persistent SQLite storage and dependency-free scoped memory retrieval
- Groq tool-calling agent with dynamically discovered MCP tools
- Custom Cloudflare MCP only — no official Cloudflare MCP and no third-party RAG MCP
- R2-backed image storage through the `pixeloracle` Worker (`https://pixeloracle.vijender935.workers.dev`)
- D1 catalog (`ai-images-catalog`) + Vectorize semantic image search
- Native MCP image content delivered directly to Telegram
- Per-user serialization and rate limiting
- Liveness/readiness endpoints, structured logs, tests and Docker support

## Architecture

```text
Telegram
   │
   ▼
Gateway / UI ── Rate Limit ── Error Boundary
   │
   ▼
Groq Agent
   │
   ├── Memory tools
   │
   └── Custom Cloudflare MCP
          │
          ▼
     pixeloracle
       ├── R2: ai-images
       ├── D1: ai-images-catalog
       └── Vectorize: ai-images-index
```

The MCP server exposes `pixeloracle` through a Cloudflare Service Binding. The bot discovers MCP tool schemas in the background after process start instead of hard-coding a separate image-search API client. Runtime configuration lives in `bot/config.py`.

## Custom Cloudflare MCP tools

MCP tools are discovered from the configured server at runtime. The Telegram gateway currently expects the image library to support tools such as:

- health
- list_images
- search_images
- process_image
- get_image
- list_r2_objects

For image delivery, the model can call `search_images`. `get_image` is an internal media-delivery primitive: the Telegram gateway fetches matching image bytes and forwards them without Google Drive or a public image URL. The text REST API does not return MCP image payloads.

## Quick start

Python 3.11 and FFmpeg are recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m bot.main
```

`bot/config.py` refuses to start unless the required variables below are set. Copying `.env.example` is not enough until the placeholder secrets are replaced with real values.

### Required environment variables

| Variable | Purpose |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token |
| `GROQ_API_KEY` | Groq API key for chat, tools, vision, and transcription |
| `ADMIN_API_KEY` | Admin bearer token for `/v1/keys` management |
| `TELEGRAM_WEBHOOK_SECRET` | Secret token required on `POST /telegram` |
| `TELEGRAM_WEBHOOK_URL` | Public HTTPS origin; startup rejects non-HTTPS values. Default: `https://telegram-bot-hnzl.onrender.com` |

### Custom Cloudflare MCP

```text
CLOUDFLARE_MCP_ENABLED=true
CLOUDFLARE_MCP_URL=https://cloudflare-mcp.vijender935.workers.dev/mcp
CLOUDFLARE_MCP_API_KEY=
CLOUDFLARE_MCP_TIMEOUT_SECONDS=30
CLOUDFLARE_MCP_RETRIES=3
```

These MCP settings have defaults in `bot/config.py`. Set `CLOUDFLARE_MCP_API_KEY` when the MCP server requires a bearer token.

### Other runtime settings

`.env.example` also lists optional Groq, storage, rate-limit, timeout, and feature-flag values, including `GROQ_MODEL`, `GROQ_VISION_MODEL`, `SANDBOX_PATH`, `MEMORY_DB_PATH`, `PORT`, and the `/v1` API limits. See that file for the full set.

No Google Drive credentials are required by the bot. Telegram uses a webhook at `/telegram`; polling is disabled (`updater=None`) for Render-safe deployments.

## Telegram UX

Conversation is prompt-first. There is no Drive menu or legacy action-tag interface.

Commands:

- `/start` — onboarding, with Settings / Memory / Reset buttons
- `/help` — command list
- `/profile` — saved preferences
- `/memory` — current conversation memory
- `/reset` — history and saved memory
- `/voice` — convert the latest reply into a voice note

Use normal language for everything else, for example:

- Summer street style wali image dikhao
- Latest ready images dikhao
- R2 mein kya pada hai?
- Next pending image process karo
- Is image ko process karo

## Runtime/deployment notes

- Python 3.11 is the supported runtime.
- The bot does not use a per-user authorization/allow-list layer; Telegram updates are accepted and memory is scoped by Telegram user ID.
- Image semantic search belongs to the custom Cloudflare MCP / Vectorize layer.
- Docker installs the ffmpeg system binary for voice/video features. Local runs can also use the `imageio-ffmpeg` binary from `requirements.txt`.
- Render deployments use the webhook endpoint and `/ready` for readiness checks; `/health` remains a liveness endpoint.
- `render.yaml` keeps the existing Render service name `Telegram-Bot`. Renaming that service would create a new Render service.
- HTTP is served by Waitress on `0.0.0.0:$PORT`.

## Migration status

1. Google Drive runtime dependency — removed
2. Modal multimodal RAG MCP dependency — removed
3. Custom Cloudflare MCP — integrated
4. Dynamic MCP tool discovery — implemented
5. Natural-language image retrieval — implemented
6. Native MCP image to Telegram delivery — implemented
7. Local memory / profile learning — retained
8. Vault + adaptive persona (mood / emotion / fantasy) — removed

## Development

```bash
ruff check bot tests
pytest
python -m compileall bot tests
```

## Docker

```bash
docker compose up --build
```

See [SECURITY.md](SECURITY.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and [CONTRIBUTING.md](CONTRIBUTING.md) for operational guidance.


## Production API

The bot exposes a versioned HTTP API at `/v1`. Telegram credentials are never exposed to external clients.

Other HTTP routes: `GET /`, `POST /telegram`, `GET /health`, `GET /ready`, `GET /metrics`.

### Create an API key

Set `ADMIN_API_KEY` in the deployment environment, then:

```bash
curl -X POST https://YOUR_HOST/v1/keys \
  -H "Authorization: Bearer $ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"my-client","scopes":["chat:write","profile:read"]}'
```

The response contains the API key **once**. Store it securely. Issued client keys use the `tb_live_` prefix.

### Chat

```bash
curl -X POST https://YOUR_HOST/v1/chat \
  -H "Authorization: Bearer tb_live_..." \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello"}'
```

Available scopes: `chat:write`, `profile:read`. `GET /v1/profile` returns the profile for the authenticated key. `GET /v1/health` is a lightweight API health check.

The API uses per-key rate limiting, request IDs, bounded AI/tool timeouts, safe error responses, and never requires the Telegram bot token.


### API identity boundary

Each API key maps to its own persistent conversation/profile identity. The API does not accept a caller-selected Telegram user ID, so one client cannot use the REST API to read or mutate another Telegram user's memory.

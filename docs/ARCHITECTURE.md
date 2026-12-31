# Architecture

MitraMesh is a Telegram bot with a shared application chat service, a versioned REST API, and a custom Cloudflare MCP image layer.

## Request lifecycle

```text
Telegram webhook (POST /telegram)
  -> gateway
  -> per-user serialization
  -> context + memory retrieval
  -> Groq LLM + bounded tool loop
  -> response rendering
  -> profile/session learning

External REST client
  -> API-key authentication + scope check
  -> per-key rate limit
  -> application ChatService
  -> context + memory retrieval
  -> Groq LLM + bounded tool loop
  -> text-only response
```

## Boundaries

- `bot/config.py`: environment parsing, defaults, and startup validation.
- `gateway/`: Telegram transport, commands, media handling and presentation.
- `api/`: versioned REST transport, authentication, scopes, rate limiting and HTTP error handling.
- `application/`: shared use-case services such as `ChatService`.
- `domain/`: conversation context, learning policy and memory-facing business logic.
- `infrastructure/`: SQLite persistence, Cloudflare MCP, media processing and external provider adapters.
- `agent/`: Groq prompt construction, response policy and runtime tool assembly.
- `core/`: errors, health, security, rate limiting, logging and observability.

## Startup

`python -m bot.main` loads `bot/config.py`, validates required environment variables, starts the Waitress HTTP server, registers the Telegram webhook, and discovers custom Cloudflare MCP tools in a background task. `/ready` can succeed before MCP discovery finishes; `/health` reports MCP availability separately.

Required startup variables: `TELEGRAM_BOT_TOKEN`, `GROQ_API_KEY`, `ADMIN_API_KEY`, and `TELEGRAM_WEBHOOK_SECRET`. `TELEGRAM_WEBHOOK_URL` must be HTTPS.

## Image retrieval

The bot talks only to the configured custom Cloudflare MCP endpoint. That MCP server reaches the `pixeloracle` Worker, which uses R2 bucket `ai-images`, D1 database `ai-images-catalog`, and Vectorize index `ai-images-index`.

On Telegram, `search_images` is the public retrieval tool. The gateway then calls `get_image` and sends the returned MCP image bytes to the user. The REST chat path stays text-only and does not expose those payloads.

## Production invariants

- Telegram and REST clients share the same application-level chat service semantics.
- REST identity is scoped to the authenticated API key; callers cannot select another user's Telegram ID.
- Tool execution is bounded by per-tool timeouts and a configurable maximum number of rounds.
- Media/base64 MCP payloads are not returned through the text REST API.
- SQLite connections use WAL + busy timeouts for the single-worker deployment model.
- `/health` is a liveness endpoint; `/ready` is the deployment readiness endpoint and returns HTTP 503 while required checks are degraded.
- Render continues to deploy the existing web service named `Telegram-Bot`.

## Scaling boundary

SQLite + in-process locks are appropriate for one worker. If the bot becomes multi-worker or needs high write concurrency, move persistence and rate limiting to PostgreSQL/Redis while keeping the application/domain interfaces unchanged.

# MitraMesh

MitraMesh is a Telegram bot with a shared Groq chat service, persistent SQLite memory, media handling, a custom Cloudflare MCP tool client, and a versioned HTTP API.

## Features

- Telegram webhook bot with natural-language chat
- Groq tool-calling agent with per-user memory search and dynamically discovered MCP tools
- SQLite conversation history, profiles, session summaries, media metadata, and API keys
- Photo and video description through Groq vision
- Voice, audio, and video transcription through Groq Whisper, with ffmpeg for video audio extraction
- Voice-note replies through gTTS
- MCP image search and native image delivery to Telegram
- REST API with scoped API keys, admin key management, and per-key rate limiting
- `/health`, `/ready`, and `/metrics` HTTP endpoints
- Docker and Render deployment files

## Setup

Python 3.11 is the runtime in `.python-version`, the Dockerfile, and CI. FFmpeg is required for video handling. Local runs can use the `imageio-ffmpeg` binary from `requirements.txt`.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m bot.main
```

`bot/config.py` loads `.env` and refuses to start when required values are missing or invalid.

`.env.example` sets `SANDBOX_PATH` and `MEMORY_DB_PATH` under `/var/data`. If that directory is missing or not writable, point those two variables at local writable paths before starting. When they are unset, `bot/config.py` uses `/tmp/bot_files` and `/tmp/bot_memory.db`.

## Environment variables

Required at startup:

| Variable | Role |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token |
| `GROQ_API_KEY` | Groq API key |
| `ADMIN_API_KEY` | Admin bearer token for `/v1/keys` |
| `TELEGRAM_WEBHOOK_SECRET` | Secret required on `POST /telegram` |
| `TELEGRAM_WEBHOOK_URL` | Public HTTPS origin. Default: `https://telegram-bot-hnzl.onrender.com`. Startup rejects non-HTTPS values |

Other variables read by `bot/config.py`:

| Variable | Default |
| --- | --- |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` |
| `GROQ_VISION_MODEL` | `qwen/qwen3.6-27b` |
| `GROQ_MAX_TOKENS` | `1200` |
| `GROQ_TEMPERATURE` | `0.95` |
| `SANDBOX_PATH` | `/var/data/bot_files` if `/var/data` exists, otherwise `/tmp/bot_files` |
| `MEMORY_DB_PATH` | `/var/data/bot_memory.db` if `/var/data` exists, otherwise `/tmp/bot_memory.db` |
| `PORT` | `8080` |
| `SERIAL_MAP_TTL_SECONDS` | `1800` |
| `MAX_HISTORY_MESSAGES` | `20` |
| `LLM_HISTORY_MESSAGES` | `8` |
| `MAX_SEND_MB` | `48` |
| `SESSION_SUMMARY_EVERY` | `8` |
| `MEDIA_DESCRIBE_ON_DOWNLOAD` | `true` |
| `MEDIA_FOLLOWUP` | `true` |
| `RATE_LIMIT_PER_MINUTE` | `20` |
| `API_RATE_LIMIT_PER_MINUTE` | `60` |
| `API_TIMEOUT_SECONDS` | `90` |
| `AI_REQUEST_TIMEOUT_SECONDS` | `75` |
| `TOOL_TIMEOUT_SECONDS` | `30` |
| `MAX_TOOL_ROUNDS` | `6` |
| `MAX_API_MESSAGE_CHARS` | `8000` |
| `LOG_LEVEL` | `INFO` |
| `CLOUDFLARE_MCP_ENABLED` | `true` |
| `CLOUDFLARE_MCP_URL` | `https://cloudflare-mcp.vijender935.workers.dev/mcp` |
| `CLOUDFLARE_MCP_API_KEY` | empty |
| `CLOUDFLARE_MCP_TIMEOUT_SECONDS` | `30` |
| `CLOUDFLARE_MCP_RETRIES` | `3` |

`scripts/backup_sqlite.sh` also reads `SQLITE_BACKUP_DIR` and `SQLITE_BACKUP_RETENTION_DAYS`.

Startup checks include: `GROQ_TEMPERATURE` between 0 and 2, `GROQ_MAX_TOKENS` between 256 and 4096, `LLM_HISTORY_MESSAGES` between 0 and `MAX_HISTORY_MESSAGES`, MCP retries 1-5, MCP timeout 3-120 seconds, API timeout 10-180 seconds, AI timeout 5-180 seconds, tool timeout 3-120 seconds, tool rounds 1-12, and API message length 100-32000.

## Run and deploy

Local process:

```bash
python -m bot.main
```

On start, the process validates config, serves HTTP with Waitress on `0.0.0.0:$PORT`, registers the Telegram webhook at `{TELEGRAM_WEBHOOK_URL}/telegram`, and discovers MCP tools in a background task. Polling is disabled.

Docker:

```bash
docker compose up --build
```

The Compose file builds the Dockerfile, loads `.env`, publishes `8080`, and mounts `/var/data`.

Render uses `render.yaml`:

- Service name: `Telegram-Bot` (legacy name kept so the existing Render service is reused)
- Runtime: Python
- Start command: `python -m bot.main`
- Health check: `/ready`
- Auto-deploy: enabled

SQLite helpers:

```bash
python scripts/migrate_sqlite.py /var/data/bot_memory.db
./scripts/backup_sqlite.sh
```

## Telegram commands

- `/start` — greeting plus Settings, Memory, and Reset buttons
- `/help` — command list
- `/profile` — saved profile
- `/memory` — current session summary
- `/reset` — clear history, profile, and saved memory
- `/voice` — send the latest reply as a voice note

Text, photos, documents, voice notes, audio, video, and video notes are handled. Settings callbacks use `settings:`, `memory:`, and `reset:` prefixes.

## HTTP endpoints

- `GET /` — service status
- `POST /telegram` — Telegram webhook; requires `X-Telegram-Bot-Api-Secret-Token`
- `GET /health` — liveness
- `GET /ready` — readiness; HTTP 503 when health is degraded
- `GET /metrics` — in-process metrics
- `GET /v1/health` — API health
- `POST /v1/chat` — chat; scope `chat:write`
- `GET /v1/profile` — profile for the authenticated key; scope `profile:read`
- `GET /v1/keys` — list keys; admin bearer token
- `POST /v1/keys` — create a key; admin bearer token
- `DELETE /v1/keys/<key_id>` — revoke a key; admin bearer token

Client API keys use the `tb_live_` prefix. REST identity is derived from the API key; callers cannot select a Telegram user ID.

## Project structure

```text
bot/main.py                 process entrypoint
bot/config.py               environment parsing and startup validation
bot/agent/                  Groq prompts, response policy, and tool assembly
bot/api/                    Flask HTTP app and /v1 routes
bot/application/            shared ChatService
bot/core/                   errors, health, logging, rate limiting, security
bot/domain/                 context, learning, memory facade
bot/gateway/                Telegram commands, media, MCP image delivery
bot/infrastructure/         SQLite, MCP client, vision, transcription, TTS
migrations/                 SQLite migration files
scripts/                    migrate and backup helpers
tests/                      pytest suite
```

## External services

The running bot calls:

- Telegram Bot API, for updates, webhook registration, and media download/upload
- Groq, for chat/tools (`langchain-groq`), vision (`https://api.groq.com/openai/v1/chat/completions`), and transcription (`https://api.groq.com/openai/v1/audio/transcriptions`, model `whisper-large-v3-turbo`)
- The custom Cloudflare MCP server at `CLOUDFLARE_MCP_URL`, using streamable HTTP and optional bearer auth
- gTTS, for voice-note audio

## Development

```bash
python -m compileall bot tests
ruff check bot tests
pytest
```

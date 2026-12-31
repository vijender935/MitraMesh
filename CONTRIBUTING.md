# Contributing

## Local setup

Use Python 3.11, install `requirements.txt`, copy `.env.example` to `.env`, and make sure FFmpeg is available.

Startup requires `TELEGRAM_BOT_TOKEN`, `GROQ_API_KEY`, `ADMIN_API_KEY`, and `TELEGRAM_WEBHOOK_SECRET`. `TELEGRAM_WEBHOOK_URL` must be an HTTPS URL. Runtime configuration is loaded from `bot/config.py`.

## Before opening a PR

```bash
python -m compileall bot tests
ruff check bot tests
pytest
```

Keep changes focused, preserve existing Telegram command compatibility, add tests for new behavior, and never commit secrets or private media.

## Architecture rule

Prefer new behavior in `domain`, `application` or `infrastructure` layers. Keep shared primitives in `core`, runtime configuration in `bot/config.py`, and Telegram-specific formatting inside `gateway`.

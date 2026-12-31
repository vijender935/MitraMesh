# Changelog

Historical entries below are preserved as written. The project is now named MitraMesh; older notes still use the earlier Telegram Bot v3 wording.

## Unreleased

- Document the current MitraMesh name, `bot/config.py` startup requirements, and the `pixeloracle` / `ai-images-catalog` image-layer names.
- Leave the Render service name `Telegram-Bot` unchanged.

## v3.0.0 — Professional Architecture

- Added production core layer for errors, health and security.
- Added per-user request serialization and rate limiting.
- Added structured action registry and application tool registry.
- Added layered memory facade and persistent semantic index.
- Added semantic Drive facade with graceful fallback.
- Added PBKDF2 vault credential migration, lockout and unlock sessions.
- Replaced Flask development server with Waitress.
- Added Docker/Compose deployment artifacts.
- Added Pytest/Ruff CI gates.
- Added verified SQLite backups and retention.
- Redesigned Telegram start/settings presentation.
- Added architecture, security and contribution documentation.

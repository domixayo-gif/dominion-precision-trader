# Dashboard and Telegram companion

## Dashboard

Install optional web dependencies with `pip install -e ".[web]"`. Set `DASHBOARD_USERNAME` and `DASHBOARD_PASSWORD` in the local environment, then run:

```bash
uvicorn dominion_trader.api:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The root page is a read-only dashboard; the status API uses HTTP Basic authentication and returns explicit unavailable values until a broker adapter is connected. Keep it bound to localhost. For remote use, place it behind a properly configured HTTPS reverse proxy and firewall; do not expose the MT5 terminal.

## Telegram

Install optional dependencies with `pip install -e ".[telegram]"`. Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_ALLOWED_USER_IDS` in the local environment. The allowlist is a comma-separated list of numeric Telegram user IDs. Start with:

```bash
python -m dominion_trader.telegram_bot
```

Only `/start`, `/help`, and `/status` are implemented. The bot is read-only and cannot open, close, or modify trades. Do not put tokens or passwords in Git or chat.

## Current scope

The dashboard and Telegram companion intentionally report that the broker is not connected. They do not fabricate account data. Trading controls, live quotes, positions, and P&L require the persistent engine, broker adapter, authenticated command workflows, and audit log to be completed and tested.

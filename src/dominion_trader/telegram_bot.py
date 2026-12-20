"""Read-only Telegram companion. It cannot submit, modify, or close trades."""
from __future__ import annotations

import logging
import os

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from .config import Settings

logger = logging.getLogger(__name__)


def _allowed(update: Update) -> bool:
    raw = os.getenv("TELEGRAM_ALLOWED_USER_IDS", "")
    allowed = {item.strip() for item in raw.split(",") if item.strip()}
    user = update.effective_user
    return bool(user and str(user.id) in allowed)


async def _reply(update: Update, message: str) -> None:
    if update.effective_message:
        await update.effective_message.reply_text(message)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    del context
    if not _allowed(update):
        await _reply(update, "Not authorized.")
        return
    await _reply(update, "Dominion Precision Trader connected. Use /status or /help.")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    del context
    if not _allowed(update):
        await _reply(update, "Not authorized.")
        return
    await _reply(update, "/status — execution mode and safety state\n/help — commands")


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    del context
    if not _allowed(update):
        await _reply(update, "Not authorized.")
        return
    settings = Settings.from_env()
    await _reply(
        update,
        f"Mode: {settings.trading_mode.upper()}\n"
        "Broker: not connected\n"
        "Live trading: DISABLED\n"
        f"Risk/trade: {settings.risk_per_trade_pct}%\n"
        f"Daily loss stop: {settings.daily_loss_limit_pct}%\n"
        "Account P&L: unavailable until broker connection.",
    )


def build_application() -> Application:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    if not token:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in the local environment")
    if not os.getenv("TELEGRAM_ALLOWED_USER_IDS", "").strip():
        raise RuntimeError("Set TELEGRAM_ALLOWED_USER_IDS before starting the bot")
    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status_command))
    return application


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    build_application().run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

# ==========================================
# BITTRADO NEWS BOT - MAIN FILE
# ==========================================

import logging
import telebot

from configuration import (
    BOT_TOKEN,
    LOGGING_ENABLED,
    LOG_FILE,
)

from database.database import init_database

from handlers.start import register_start_handlers
from handlers.admin import register_admin_handlers
from handlers.broadcast import register_broadcast_handlers
from handlers.dashboard import register_dashboard_handlers
from handlers.users import register_user_handlers
from handlers.statistics import register_statistics_handlers
from handlers.backup import register_backup_handlers
from handlers.news_management import register_news_management_handlers

from services.news_scheduler import start_scheduler


# Logging setup
if LOGGING_ENABLED:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler()
        ]
    )

logger = logging.getLogger(__name__)


# Telegram bot instance
bot = telebot.TeleBot(
    BOT_TOKEN,
    parse_mode="HTML"
)


def register_handlers():

    register_start_handlers(bot)
    register_admin_handlers(bot)
    register_broadcast_handlers(bot)
    register_dashboard_handlers(bot)
    register_user_handlers(bot)
    register_statistics_handlers(bot)
    register_backup_handlers(bot)
    register_news_management_handlers(bot)

    logger.info("All handlers registered.")


def main():

    logger.info("Starting BITTRADO News Bot...")

    # Initialize database
    init_database()

    # Register handlers
    register_handlers()

    # Start automatic news and backup scheduler
    start_scheduler(bot)

    logger.info("BITTRADO News Bot is running.")

    # Start polling
    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30
    )


if __name__ == "__main__":

    try:
        main()

    except KeyboardInterrupt:
        logger.info("Bot stopped manually.")

    except Exception:
        logger.exception("Bot startup failed.")

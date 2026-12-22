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

from services.news_scheduler import (
    start_scheduler,
    stop_scheduler,
)


# ==========================================
# LOGGING SETUP
# ==========================================

if LOGGING_ENABLED:

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(
                LOG_FILE,
                encoding="utf-8"
            ),
            logging.StreamHandler()
        ]
    )

else:

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )


logger = logging.getLogger(__name__)


# ==========================================
# TELEGRAM BOT INSTANCE
# ==========================================

bot = telebot.TeleBot(
    BOT_TOKEN,
    parse_mode="HTML"
)


# ==========================================
# REGISTER HANDLERS
# ==========================================

def register_handlers():

    register_start_handlers(bot)

    register_admin_handlers(bot)

    register_broadcast_handlers(bot)

    register_dashboard_handlers(bot)

    register_user_handlers(bot)

    register_statistics_handlers(bot)

    register_backup_handlers(bot)

    register_news_management_handlers(bot)

    logger.info(
        "All handlers registered successfully."
    )


# ==========================================
# MAIN APPLICATION
# ==========================================

def main():

    scheduler_started = False

    try:

        logger.info(
            "Starting BITTRADO News Bot..."
        )

        # Initialize database
        init_database()

        logger.info(
            "Database initialized."
        )

        # Register Telegram handlers
        register_handlers()

        # Start automatic news scheduler
        start_scheduler(bot)

        scheduler_started = True

        logger.info(
            "BITTRADO News Bot is running."
        )

        # Start Telegram polling
        bot.infinity_polling(
            skip_pending=True,
            timeout=30,
            long_polling_timeout=30
        )

    finally:

        # Stop scheduler safely
        if scheduler_started:

            try:

                stop_scheduler()

            except Exception:

                logger.exception(
                    "Scheduler shutdown failed."
                )

        logger.info(
            "BITTRADO News Bot stopped."
        )


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        logger.info(
            "Bot stopped manually."
        )

    except Exception:

        logger.exception(
            "BITTRADO startup/runtime error."
        )

# ==========================================
# BITTRADO NEWS BOT
# TELEGRAM CHANNEL PUBLISHER
# ==========================================

import logging
import telebot

from configuration import (
    BOT_TOKEN,
    BOT_ENABLED,
    CHANNEL_ID
)

from database.database import (
    save_post,
    save_error
)


# ==========================================
# LOGGER & TELEGRAM BOT
# ==========================================

logger = logging.getLogger(__name__)

bot = telebot.TeleBot(BOT_TOKEN)


# ==========================================
# SAFE ERROR LOGGER
# ==========================================

def log_publish_error(error):

    try:

        save_error(
            "NEWS_PUBLISH_ERROR",
            str(error)
        )

    except Exception:

        logger.exception(
            "Could not save publishing error to database."
        )


# ==========================================
# SEND TEXT MESSAGE
# ==========================================

def send_text_message(caption):

    return bot.send_message(
        CHANNEL_ID,
        caption,
        parse_mode="HTML",
        disable_web_page_preview=False
    )


# ==========================================
# PUBLISH NEWS
# ==========================================

def publish_news(
    title,
    caption,
    category,
    source_name,
    source_url,
    image_url=None,
    language="English"
):

    # Check bot status
    if not BOT_ENABLED:

        return {
            "success": False,
            "error": "BITTRADO publishing is disabled."
        }

    if not caption or not isinstance(caption, str):

        return {
            "success": False,
            "error": "Invalid news caption."
        }

    message = None
    published_with_image = False

    # ======================================
    # TELEGRAM PUBLISHING
    # ======================================

    try:

        # Telegram photo caption limit
        if image_url and len(caption) <= 1024:

            try:

                message = bot.send_photo(
                    CHANNEL_ID,
                    photo=image_url,
                    caption=caption,
                    parse_mode="HTML"
                )

                published_with_image = True

            except Exception as image_error:

                logger.warning(
                    "Image publishing failed. "
                    "Trying text publishing: %s",
                    image_error
                )

        # Text fallback
        if message is None:

            if len(caption) > 4096:

                return {
                    "success": False,
                    "error": "Caption exceeds Telegram message limit."
                }

            message = send_text_message(
                caption
            )

    except Exception as telegram_error:

        log_publish_error(
            telegram_error
        )

        logger.exception(
            "Telegram publishing failed."
        )

        return {
            "success": False,
            "error": str(telegram_error)
        }

    # ======================================
    # DATABASE SAVE
    # ======================================

    try:

        post_id = save_post(

            title=title,

            category=category,

            description=caption,

            source_name=source_name,

            source_url=source_url,

            image_url=(
                image_url
                if published_with_image
                else None
            ),

            telegram_message_id=message.message_id,

            channel_id=str(CHANNEL_ID),

            language=language,

            status="published"

        )

        logger.info(
            "News published and saved. Message ID: %s",
            message.message_id
        )

        return {
            "success": True,
            "post_id": post_id,
            "message_id": message.message_id,
            "database_saved": True
        }

    except Exception as database_error:

        log_publish_error(
            database_error
        )

        logger.exception(
            "Telegram post succeeded, but database save failed."
        )

        # Telegram message is already published.
        # Do not report this as a publishing failure.
        return {
            "success": True,
            "post_id": None,
            "message_id": message.message_id,
            "database_saved": False,
            "warning": str(database_error)
        }


# ==========================================
# PUBLISHER READY
# ==========================================

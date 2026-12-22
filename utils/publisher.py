# ==========================================
# BITTRADO NEWS BOT
# TELEGRAM CHANNEL PUBLISHER
# ==========================================

import telebot

from configuration import (
    BOT_TOKEN,
    CHANNEL_ID
)

from database.database import save_post, save_error


bot = telebot.TeleBot(BOT_TOKEN)


def publish_news(
    title,
    caption,
    category,
    source_name,
    source_url,
    image_url=None,
    language="English"
):

    try:
        message = None

        # Publish with image
        if image_url:

            message = bot.send_photo(
                CHANNEL_ID,
                photo=image_url,
                caption=caption,
                parse_mode="HTML"
            )

        # Publish text only
        else:

            message = bot.send_message(
                CHANNEL_ID,
                caption,
                parse_mode="HTML",
                disable_web_page_preview=False
            )

        # Save successful post
        post_id = save_post(
            title=title,
            category=category,
            description=caption,
            source_name=source_name,
            source_url=source_url,
            image_url=image_url,
            telegram_message_id=message.message_id,
            channel_id=str(CHANNEL_ID),
            language=language,
            status="published"
        )

        return {
            "success": True,
            "post_id": post_id,
            "message_id": message.message_id
        }

    except Exception as error:

        save_error(
            "NEWS_PUBLISH_ERROR",
            str(error)
        )

        return {
            "success": False,
            "error": str(error)
        }


# ==========================================
# PUBLISHER READY
# ==========================================

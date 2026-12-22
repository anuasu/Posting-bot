# ==========================================
# BITTRADO NEWS MANAGEMENT
# ==========================================

from telebot import types

from configuration import ADMIN_IDS
from services.news_fetcher import fetch_all_news
from services.news_filter import filter_news
from services.caption_generator import generate_caption
from utils.publisher import publish_news


def register_news_management_handlers(bot):

    @bot.message_handler(commands=["news"])
    def news_command(message):

        if message.from_user.id not in ADMIN_IDS:
            return

        keyboard = types.InlineKeyboardMarkup(row_width=1)

        keyboard.add(
            types.InlineKeyboardButton(
                "🔄 Fetch Latest News",
                callback_data="news_fetch"
            ),
            types.InlineKeyboardButton(
                "📊 News Status",
                callback_data="news_status"
            ),
            types.InlineKeyboardButton(
                "⬅️ Admin Panel",
                callback_data="admin_home"
            )
        )

        bot.send_message(
            message.chat.id,
            "📰 <b>BITTRADO NEWS MANAGEMENT</b>\n\n"
            "Manage automatic news collection and publishing.",
            parse_mode="HTML",
            reply_markup=keyboard
        )

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("news_")
    )
    def news_callbacks(call):

        if call.from_user.id not in ADMIN_IDS:
            bot.answer_callback_query(
                call.id,
                "Access denied."
            )
            return

        if call.data == "news_fetch":

            bot.answer_callback_query(
                call.id,
                "Fetching news..."
            )

            try:
                all_news = fetch_all_news()
                filtered_news = filter_news(all_news)

                if not filtered_news:
                    bot.send_message(
                        call.message.chat.id,
                        "ℹ️ No new relevant news found."
                    )
                    return

                bot.send_message(
                    call.message.chat.id,
                    f"✅ Found {len(filtered_news)} new news items.\n"
                    "Automatic publishing will handle them."
                )

            except Exception as error:

                bot.send_message(
                    call.message.chat.id,
                    f"❌ News fetch failed: {error}"
                )

        elif call.data == "news_status":

            bot.answer_callback_query(call.id)

            bot.send_message(
                call.message.chat.id,
                "📰 <b>NEWS SYSTEM STATUS</b>\n\n"
                "News collection: Configured\n"
                "Duplicate filtering: Enabled\n"
                "Publishing: Scheduler controlled",
                parse_mode="HTML"
            )

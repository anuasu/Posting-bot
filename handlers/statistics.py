# ==========================================
# BITTRADO NEWS BOT
# STATISTICS SYSTEM
# ==========================================

from datetime import datetime, timedelta

import pytz
from telebot import types

from configuration import ADMIN_IDS, TIMEZONE
from database.database import get_connection


# ---------- ADMIN CHECK ----------

def is_admin(user_id):
    return user_id in ADMIN_IDS


# ---------- GET STATISTICS ----------

def get_statistics(days=1):

    timezone = pytz.timezone(TIMEZONE)
    today = datetime.now(timezone).date()

    start_date = today - timedelta(days=days - 1)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN category IN (
                'Bitcoin', 'Ethereum', 'Solana', 'Altcoins',
                'Indian Crypto News'
            ) THEN 1 ELSE 0 END) AS crypto,
            SUM(CASE WHEN category = 'Gold & Silver'
                THEN 1 ELSE 0 END) AS gold,
            SUM(CASE WHEN category = 'Stock Market'
                THEN 1 ELSE 0 END) AS stocks,
            SUM(CASE WHEN category = 'Global Financial News'
                THEN 1 ELSE 0 END) AS global_news
        FROM posts
        WHERE status = 'published'
        AND DATE(published_at) BETWEEN ? AND ?
    """, (
        start_date.strftime("%Y-%m-%d"),
        today.strftime("%Y-%m-%d")
    ))

    result = cursor.fetchone()
    connection.close()

    return {
        "total": result["total"] or 0,
        "crypto": result["crypto"] or 0,
        "gold": result["gold"] or 0,
        "stocks": result["stocks"] or 0,
        "global": result["global_news"] or 0
    }


# ---------- FORMAT STATISTICS ----------

def format_statistics(title, days):

    stats = get_statistics(days)

    return (
        f"📊 <b>{title}</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"📰 Total Posts: {stats['total']}\n\n"
        f"₿ Crypto News: {stats['crypto']}\n"
        f"🥇 Gold & Silver: {stats['gold']}\n"
        f"📈 Stock Market: {stats['stocks']}\n"
        f"🌍 Global News: {stats['global']}\n\n"
        "━━━━━━━━━━━━━━━━━━"
    )


# ---------- REGISTER HANDLERS ----------

def register_statistics_handlers(bot):

    @bot.message_handler(commands=["stats"])
    def statistics_command(message):

        if not is_admin(message.from_user.id):
            bot.reply_to(message, "⛔ Access Denied.")
            return

        keyboard = types.InlineKeyboardMarkup(row_width=2)

        keyboard.add(
            types.InlineKeyboardButton(
                "📅 Daily",
                callback_data="stats_daily"
            ),
            types.InlineKeyboardButton(
                "📆 Weekly",
                callback_data="stats_weekly"
            )
        )

        keyboard.add(
            types.InlineKeyboardButton(
                "🗓️ Monthly",
                callback_data="stats_monthly"
            )
        )

        bot.send_message(
            message.chat.id,
            "📊 <b>BITTRADO STATISTICS</b>\n\n"
            "Select a report period:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("stats_")
    )
    def statistics_callback(call):

        if not is_admin(call.from_user.id):
            bot.answer_callback_query(
                call.id,
                "⛔ Access Denied!",
                show_alert=True
            )
            return

        reports = {
            "stats_daily": ("DAILY STATISTICS", 1),
            "stats_weekly": ("WEEKLY STATISTICS", 7),
            "stats_monthly": ("MONTHLY STATISTICS", 30)
        }

        if call.data not in reports:
            bot.answer_callback_query(call.id)
            return

        title, days = reports[call.data]

        bot.edit_message_text(
            format_statistics(title, days),
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML"
        )

        bot.answer_callback_query(
            call.id,
            "Statistics updated!"
        )


# ==========================================
# STATISTICS SYSTEM READY
# ==========================================

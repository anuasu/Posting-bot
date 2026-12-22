# ==========================================
# BITTRADO NEWS BOT
# DASHBOARD SYSTEM
# ==========================================

import telebot
from telebot import types

from configuration import BOT_TOKEN, ADMIN_IDS

from database.database import (
    get_total_users,
    get_active_users,
    get_total_posts,
    get_today_posts
)


bot = telebot.TeleBot(BOT_TOKEN)


# ---------- ADMIN CHECK ----------

def is_admin(user_id):
    return user_id in ADMIN_IDS


# ---------- DASHBOARD TEXT ----------

def get_dashboard_text():

    total_users = get_total_users()
    active_users = get_active_users()
    total_posts = get_total_posts()
    today_posts = len(get_today_posts())

    return (
        "🦅 <b>BITTRADO DASHBOARD</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"

        "👥 <b>USER STATISTICS</b>\n"
        f"• Total Users: {total_users}\n"
        f"• Active Users: {active_users}\n\n"

        "📰 <b>NEWS STATISTICS</b>\n"
        f"• Today's Posts: {today_posts}\n"
        f"• Total Published: {total_posts}\n\n"

        "🤖 <b>BOT INFORMATION</b>\n"
        "• Status: Running\n"
        "• News Check: Every 20 Minutes\n\n"

        "━━━━━━━━━━━━━━━━━━\n"
        "BITTRADO ADMIN SYSTEM"
    )


# ---------- DASHBOARD KEYBOARD ----------

def dashboard_keyboard():

    keyboard = types.InlineKeyboardMarkup()

    keyboard.add(
        types.InlineKeyboardButton(
            "🔄 Refresh Dashboard",
            callback_data="refresh_dashboard"
        )
    )

    return keyboard


# ---------- REGISTER HANDLERS ----------

def register_dashboard_handlers(bot):

    @bot.message_handler(commands=["dashboard"])
    def dashboard_command(message):

        if not is_admin(message.from_user.id):
            bot.reply_to(
                message,
                "⛔ Access Denied."
            )
            return

        bot.send_message(
            message.chat.id,
            get_dashboard_text(),
            reply_markup=dashboard_keyboard(),
            parse_mode="HTML"
        )

    @bot.callback_query_handler(
        func=lambda call: call.data == "refresh_dashboard"
    )
    def refresh_dashboard(call):

        if not is_admin(call.from_user.id):
            bot.answer_callback_query(
                call.id,
                "⛔ Access Denied!",
                show_alert=True
            )
            return

        bot.edit_message_text(
            get_dashboard_text(),
            call.message.chat.id,
            call.message.message_id,
            reply_markup=dashboard_keyboard(),
            parse_mode="HTML"
        )

        bot.answer_callback_query(
            call.id,
            "Dashboard updated!"
        )


# ==========================================
# DASHBOARD SYSTEM READY
# ==========================================

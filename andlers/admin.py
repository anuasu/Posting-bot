# ==========================================
# BITTRADO NEWS BOT
# ADMIN PANEL
# ==========================================

import telebot
from telebot import types

from configuration import ADMIN_IDS

from database.database import (
    get_total_users,
    get_active_users,
    get_total_posts,
    get_today_posts
)


# ---------- ADMIN CHECK ----------

def is_admin(user_id):
    return user_id in ADMIN_IDS


# ---------- ADMIN KEYBOARD ----------

def admin_keyboard():

    keyboard = types.InlineKeyboardMarkup(row_width=2)

    keyboard.add(
        types.InlineKeyboardButton(
            "📊 Dashboard",
            callback_data="admin_dashboard"
        ),
        types.InlineKeyboardButton(
            "📰 News Management",
            callback_data="admin_news"
        )
    )

    keyboard.add(
        types.InlineKeyboardButton(
            "📚 Post History",
            callback_data="admin_history"
        ),
        types.InlineKeyboardButton(
            "📢 Broadcast",
            callback_data="admin_broadcast"
        )
    )

    keyboard.add(
        types.InlineKeyboardButton(
            "👥 User Management",
            callback_data="admin_users"
        ),
        types.InlineKeyboardButton(
            "📈 Statistics",
            callback_data="admin_statistics"
        )
    )

    keyboard.add(
        types.InlineKeyboardButton(
            "💾 Backup & Recovery",
            callback_data="admin_backup"
        ),
        types.InlineKeyboardButton(
            "⚙️ Bot Settings",
            callback_data="admin_settings"
        )
    )

    return keyboard


# ---------- DASHBOARD ----------

def dashboard_text():

    total_users = get_total_users()
    active_users = get_active_users()
    total_posts = get_total_posts()
    today_posts = len(get_today_posts())

    return (
        "🦅 <b>BITTRADO DASHBOARD</b>\n\n"
        f"👥 Total Users: <b>{total_users}</b>\n"
        f"🟢 Active Users: <b>{active_users}</b>\n\n"
        f"📰 Today's Posts: <b>{today_posts}</b>\n"
        f"📚 Total Published Posts: <b>{total_posts}</b>\n\n"
        "🤖 Bot Status: <b>Running</b>"
    )


# ---------- REGISTER ADMIN HANDLERS ----------

def register_admin_handlers(bot):

    # ADMIN COMMAND
    @bot.message_handler(commands=["admin"])
    def open_admin_panel(message):

        if not is_admin(message.from_user.id):
            bot.reply_to(
                message,
                "⛔ You are not authorized to access this panel."
            )
            return

        bot.send_message(
            message.chat.id,
            "🦅 <b>BITTRADO ADMIN PANEL</b>\n\n"
            "Welcome, Admin!\n\n"
            "Select an option below:",
            reply_markup=admin_keyboard(),
            parse_mode="HTML"
        )

    # ADMIN BUTTON CALLBACKS
    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("admin_")
    )
    def admin_callbacks(call):

        if not is_admin(call.from_user.id):
            bot.answer_callback_query(
                call.id,
                "⛔ Access Denied!",
                show_alert=True
            )
            return

        if call.data == "admin_dashboard":

            bot.edit_message_text(
                dashboard_text(),
                call.message.chat.id,
                call.message.message_id,
                reply_markup=admin_keyboard(),
                parse_mode="HTML"
            )

        elif call.data == "admin_news":

            text = (
                "📰 <b>NEWS MANAGEMENT</b>\n\n"
                "News management options will be connected here."
            )

        elif call.data == "admin_history":

            text = (
                "📚 <b>POST HISTORY</b>\n\n"
                "Date-wise post history will be connected here."
            )

        elif call.data == "admin_broadcast":

            text = (
                "📢 <b>BROADCAST PANEL</b>\n\n"
                "Broadcast system will be connected here."
            )

        elif call.data == "admin_users":

            text = (
                "👥 <b>USER MANAGEMENT</b>\n\n"
                f"Total Users: {get_total_users()}\n"
                f"Active Users: {get_active_users()}"
            )

        elif call.data == "admin_statistics":

            text = (
                "📈 <b>STATISTICS</b>\n\n"
                f"Today's Posts: {len(get_today_posts())}\n"
                f"Total Posts: {get_total_posts()}"
            )

        elif call.data == "admin_backup":

            text = (
                "💾 <b>BACKUP & RECOVERY</b>\n\n"
                "Backup and recovery options will be connected here."
            )

        elif call.data == "admin_settings":

            text = (
                "⚙️ <b>BOT SETTINGS</b>\n\n"
                "Bot settings will be connected here."
            )

        else:
            text = "Unknown option."

        if call.data != "admin_dashboard":

            keyboard = types.InlineKeyboardMarkup()

            keyboard.add(
                types.InlineKeyboardButton(
                    "⬅️ Back to Admin Panel",
                    callback_data="admin_home"
                )
            )

            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard,
                parse_mode="HTML"
            )

        bot.answer_callback_query(call.id)

    # BACK TO ADMIN HOME
    @bot.callback_query_handler(
        func=lambda call: call.data == "admin_home"
    )
    def admin_home_callback(call):

        if not is_admin(call.from_user.id):
            bot.answer_callback_query(
                call.id,
                "⛔ Access Denied!",
                show_alert=True
            )
            return

        bot.edit_message_text(
            "🦅 <b>BITTRADO ADMIN PANEL</b>\n\n"
            "Welcome, Admin!\n\n"
            "Select an option below:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=admin_keyboard(),
            parse_mode="HTML"
        )

        bot.answer_callback_query(call.id)


# ==========================================
# ADMIN PANEL READY
# ==========================================

# ==========================================
# BITTRADO - ADMIN PANEL
# ==========================================

from telebot import types

from configuration import ADMIN_IDS, BOT_ENABLED, NEWS_CHECK_INTERVAL, MIN_POST_INTERVAL, MAX_POSTS_PER_DAY
from database.database import (
    get_total_users,
    get_active_users,
    get_total_posts,
    get_today_posts,
    get_posts_by_date,
)
from handlers.backup import backup_keyboard


def is_admin(user_id):
    return user_id in ADMIN_IDS


def admin_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton("📊 Dashboard", callback_data="admin_dashboard"),
        types.InlineKeyboardButton("📰 News Management", callback_data="admin_news"),
        types.InlineKeyboardButton("📚 Post History", callback_data="admin_history"),
        types.InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"),
        types.InlineKeyboardButton("👥 User Management", callback_data="admin_users"),
        types.InlineKeyboardButton("📈 Statistics", callback_data="admin_statistics"),
        types.InlineKeyboardButton("💾 Backup & Recovery", callback_data="admin_backup"),
        types.InlineKeyboardButton("⚙️ Bot Settings", callback_data="admin_settings"),
    )
    return keyboard


def dashboard_text():
    return (
        "🦅 <b>BITTRADO DASHBOARD</b>\n\n"
        f"👥 Total Users: <b>{get_total_users()}</b>\n"
        f"🟢 Active Users: <b>{get_active_users()}</b>\n\n"
        f"📰 Today's Posts: <b>{len(get_today_posts())}</b>\n"
        f"📚 Total Published Posts: <b>{get_total_posts()}</b>\n\n"
        f"🤖 Bot Status: <b>{'Enabled' if BOT_ENABLED else 'Disabled'}</b>"
    )


def _back_button(callback="admin_home"):
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data=callback))
    return keyboard


def _section_keyboard(buttons):
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for label, callback in buttons:
        keyboard.add(types.InlineKeyboardButton(label, callback_data=callback))
    keyboard.add(types.InlineKeyboardButton("⬅️ Back to Admin Panel", callback_data="admin_home"))
    return keyboard


def register_admin_handlers(bot):
    @bot.message_handler(commands=["admin"])
    def open_admin_panel(message):
        if not is_admin(message.from_user.id):
            bot.reply_to(message, "⛔ You are not authorized to access this panel.")
            return
        bot.send_message(
            message.chat.id,
            "🦅 <b>BITTRADO ADMIN PANEL</b>\n\nSelect an option:",
            reply_markup=admin_keyboard(),
            parse_mode="HTML",
        )

    @bot.callback_query_handler(func=lambda call: bool(call.data) and call.data.startswith("admin_"))
    def admin_callbacks(call):
        if not is_admin(call.from_user.id):
            bot.answer_callback_query(call.id, "⛔ Access denied!", show_alert=True)
            return

        data = call.data
        chat_id = call.message.chat.id
        message_id = call.message.message_id

        if data == "admin_home":
            bot.edit_message_text(
                "🦅 <b>BITTRADO ADMIN PANEL</b>\n\nSelect an option:",
                chat_id, message_id, reply_markup=admin_keyboard(), parse_mode="HTML",
            )
        elif data == "admin_dashboard":
            bot.edit_message_text(
                dashboard_text(), chat_id, message_id,
                reply_markup=admin_keyboard(), parse_mode="HTML",
            )
        elif data == "admin_news":
            keyboard = _section_keyboard([
                ("🔄 Fetch Latest News", "news_fetch"),
                ("📊 News Status", "news_status"),
            ])
            bot.edit_message_text(
                "📰 <b>NEWS MANAGEMENT</b>\n\nUse the buttons to fetch available news or view collection status.",
                chat_id, message_id, reply_markup=keyboard, parse_mode="HTML",
            )
        elif data == "admin_history":
            posts = get_today_posts()
            lines = ["📚 <b>RECENT POST HISTORY</b>", ""]
            if not posts:
                lines.append("No posts recorded for today.")
            else:
                for row in posts[-15:][::-1]:
                    title = str(row["title"] if hasattr(row, "keys") else row[0])
                    category = str(row["category"] if hasattr(row, "keys") else "News")
                    lines.append(f"• {title[:100]} ({category})")
            bot.edit_message_text(
                "\n".join(lines), chat_id, message_id,
                reply_markup=_back_button(), parse_mode="HTML",
            )
        elif data == "admin_broadcast":
            bot.edit_message_text(
                "📢 <b>BROADCAST</b>\n\nSend <code>/broadcast</code> to open the broadcast workflow. The broadcast handler will guide you through sending a message.",
                chat_id, message_id, reply_markup=_back_button(), parse_mode="HTML",
            )
        elif data == "admin_users":
            keyboard = _section_keyboard([
                ("👥 Open User Management", "users_refresh"),
                ("🔎 Search User", "users_search"),
                ("📋 List Users", "users_list"),
            ])
            bot.edit_message_text(
                "👥 <b>USER MANAGEMENT</b>\n\n"
                f"Total users: <b>{get_total_users()}</b>\n"
                f"Active users: <b>{get_active_users()}</b>",
                chat_id, message_id, reply_markup=keyboard, parse_mode="HTML",
            )
        elif data == "admin_statistics":
            keyboard = _section_keyboard([
                ("📅 Daily Statistics", "stats_daily"),
                ("📆 Weekly Statistics", "stats_weekly"),
                ("🗓 Monthly Statistics", "stats_monthly"),
            ])
            bot.edit_message_text(
                "📈 <b>STATISTICS</b>\n\n"
                f"Today's posts: <b>{len(get_today_posts())}</b>\n"
                f"Total posts: <b>{get_total_posts()}</b>",
                chat_id, message_id, reply_markup=keyboard, parse_mode="HTML",
            )
        elif data == "admin_backup":
            bot.edit_message_text(
                "💾 <b>BACKUP &amp; RECOVERY</b>\n\nChoose a backup operation:",
                chat_id, message_id, reply_markup=backup_keyboard(), parse_mode="HTML",
            )
        elif data == "admin_settings":
            bot.edit_message_text(
                "⚙️ <b>BOT CONFIGURATION</b>\n\n"
                f"Automatic news publishing: <b>{'Enabled' if BOT_ENABLED else 'Disabled'}</b>\n"
                f"News check interval: <b>{NEWS_CHECK_INTERVAL} minute(s)</b>\n"
                f"Minimum post gap: <b>{MIN_POST_INTERVAL} minute(s)</b>\n"
                f"Daily post limit: <b>{MAX_POSTS_PER_DAY}</b>\n\n"
                "These values are read-only here. Edit configuration.py to change them.",
                chat_id, message_id, reply_markup=_back_button(), parse_mode="HTML",
            )
        else:
            bot.answer_callback_query(call.id, "Unknown admin option.", show_alert=True)
            return

        bot.answer_callback_query(call.id)

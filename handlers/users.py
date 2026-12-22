# ==========================================
# BITTRADO NEWS BOT
# USER MANAGEMENT SYSTEM
# ==========================================

from telebot import types

from configuration import ADMIN_IDS

from database.database import (
    get_total_users,
    get_active_users,
    get_all_users,
    get_user
)


# ---------- ADMIN CHECK ----------

def is_admin(user_id):
    return user_id in ADMIN_IDS


# ---------- REGISTER HANDLERS ----------

def register_user_handlers(bot):

    # USER MANAGEMENT COMMAND
    @bot.message_handler(commands=["users"])
    def users_command(message):

        if not is_admin(message.from_user.id):
            bot.reply_to(message, "⛔ Access Denied.")
            return

        keyboard = types.InlineKeyboardMarkup(row_width=1)

        keyboard.add(
            types.InlineKeyboardButton(
                "🔍 Search User",
                callback_data="users_search"
            ),
            types.InlineKeyboardButton(
                "📋 Recent Users",
                callback_data="users_list"
            ),
            types.InlineKeyboardButton(
                "🔄 Refresh",
                callback_data="users_refresh"
            )
        )

        text = (
            "👥 <b>BITTRADO USER MANAGEMENT</b>\n\n"
            f"Total Users: {get_total_users()}\n"
            f"Active Users: {get_active_users()}"
        )

        bot.send_message(
            message.chat.id,
            text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    # ---------- CALLBACKS ----------

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("users_")
    )
    def users_callbacks(call):

        if not is_admin(call.from_user.id):
            bot.answer_callback_query(
                call.id,
                "⛔ Access Denied!",
                show_alert=True
            )
            return

        if call.data == "users_search":

            bot.answer_callback_query(call.id)

            msg = bot.send_message(
                call.message.chat.id,
                "🔍 Send the Telegram User ID to search:"
            )

            bot.register_next_step_handler(
                msg,
                search_user
            )

        elif call.data == "users_list":

            users = get_all_users()[:10]

            if not users:
                text = "No users found."
            else:
                text = "📋 <b>RECENT USERS</b>\n\n"

                for index, user in enumerate(users, 1):
                    username = user["username"] or "No Username"

                    text += (
                        f"{index}. {user['first_name'] or 'User'}\n"
                        f"Username: @{username if username != 'No Username' else 'Not Set'}\n"
                        f"ID: <code>{user['user_id']}</code>\n\n"
                    )

            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                parse_mode="HTML"
            )

            bot.answer_callback_query(call.id)

        elif call.data == "users_refresh":

            text = (
                "👥 <b>BITTRADO USER MANAGEMENT</b>\n\n"
                f"Total Users: {get_total_users()}\n"
                f"Active Users: {get_active_users()}"
            )

            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=call.message.reply_markup,
                parse_mode="HTML"
            )

            bot.answer_callback_query(
                call.id,
                "Updated!"
            )

    # ---------- SEARCH USER ----------

    def search_user(message):

        if not is_admin(message.from_user.id):
            return

        try:
            user_id = int(message.text.strip())
        except (ValueError, AttributeError):
            bot.reply_to(
                message,
                "❌ Please send a valid numeric Telegram User ID."
            )
            return

        user = get_user(user_id)

        if not user:
            bot.reply_to(
                message,
                "❌ User not found in database."
            )
            return

        username = user["username"] or "Not Set"
        first_name = user["first_name"] or "Not Set"

        text = (
            "👤 <b>USER DETAILS</b>\n\n"
            f"Name: {first_name}\n"
            f"Username: @{username if username != 'Not Set' else username}\n"
            f"User ID: <code>{user_id}</code>\n"
            f"Joined: {user['joined_at']}\n"
            f"Last Active: {user['last_active']}\n"
            f"Blocked: {'Yes' if user['is_blocked'] else 'No'}"
        )

        bot.send_message(
            message.chat.id,
            text,
            parse_mode="HTML"
        )


# ==========================================
# USER MANAGEMENT READY
# ==========================================

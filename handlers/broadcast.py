# ==========================================
# BITTRADO NEWS BOT
# BROADCAST SYSTEM
# ==========================================

from telebot import types

from configuration import ADMIN_IDS
from database.database import get_all_users


# ---------- ADMIN CHECK ----------

def is_admin(user_id):
    return user_id in ADMIN_IDS


# ---------- BROADCAST HANDLERS ----------

def register_broadcast_handlers(bot):

    @bot.message_handler(commands=["broadcast"])
    def start_broadcast(message):

        if not is_admin(message.from_user.id):
            bot.reply_to(
                message,
                "⛔ You are not authorized."
            )
            return

        keyboard = types.InlineKeyboardMarkup()

        keyboard.add(
            types.InlineKeyboardButton(
                "❌ Cancel",
                callback_data="cancel_broadcast"
            )
        )

        bot.reply_to(
            message,
            "📢 <b>BITTRADO BROADCAST</b>\n\n"
            "Send the message or photo you want to broadcast.\n\n"
            "Supported: Text and Photo.",
            reply_markup=keyboard,
            parse_mode="HTML"
        )

        bot.register_next_step_handler(
            message,
            process_broadcast
        )

    # ---------- PROCESS BROADCAST ----------

    def process_broadcast(message):

        if not is_admin(message.from_user.id):
            return

        if message.text == "/cancel":
            bot.reply_to(
                message,
                "❌ Broadcast cancelled."
            )
            return

        users = get_all_users()

        if not users:
            bot.reply_to(
                message,
                "No users found."
            )
            return

        total = len(users)
        successful = 0
        failed = 0

        status_message = bot.reply_to(
            message,
            "📢 Broadcasting started..."
        )

        for user in users:

            user_id = user["user_id"]

            if user.get("is_blocked", 0):
                continue

            try:
                bot.copy_message(
                    chat_id=user_id,
                    from_chat_id=message.chat.id,
                    message_id=message.message_id
                )

                successful += 1

            except Exception:
                failed += 1

        # ---------- RESULT ----------

        bot.edit_message_text(
            "✅ <b>BROADCAST COMPLETED</b>\n\n"
            f"👥 Total Users: {total}\n"
            f"✅ Successful: {successful}\n"
            f"❌ Failed: {failed}",
            status_message.chat.id,
            status_message.message_id,
            parse_mode="HTML"
        )

    # ---------- CANCEL BROADCAST ----------

    @bot.callback_query_handler(
        func=lambda call: call.data == "cancel_broadcast"
    )
    def cancel_broadcast(call):

        if not is_admin(call.from_user.id):
            bot.answer_callback_query(
                call.id,
                "Access Denied!",
                show_alert=True
            )
            return

        bot.answer_callback_query(
            call.id,
            "Broadcast cancelled."
        )

        bot.edit_message_text(
            "❌ Broadcast cancelled.",
            call.message.chat.id,
            call.message.message_id
        )


# ==========================================
# BROADCAST SYSTEM READY
# ==========================================

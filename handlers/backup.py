# ==========================================
# BITTRADO NEWS BOT
# BACKUP & RECOVERY HANDLERS
# ==========================================

import os
import uuid

from telebot import types

from configuration import ADMIN_IDS

from utils.backup_manager import (
    create_backup,
    get_available_backups,
    restore_backup
)


# Temporary recovery states
recovery_states = {}


# ---------- ADMIN CHECK ----------

def is_admin(user_id):
    return user_id in ADMIN_IDS


# ---------- BACKUP MENU ----------

def backup_keyboard():

    keyboard = types.InlineKeyboardMarkup(row_width=1)

    keyboard.add(
        types.InlineKeyboardButton(
            "📥 Manual Backup",
            callback_data="backup_create"
        ),
        types.InlineKeyboardButton(
            "📂 Available Backups",
            callback_data="backup_list"
        ),
        types.InlineKeyboardButton(
            "♻️ Manual Recovery",
            callback_data="backup_recovery"
        ),
        types.InlineKeyboardButton(
            "⬅️ Admin Panel",
            callback_data="backup_home"
        )
    )

    return keyboard


# ---------- REGISTER HANDLERS ----------

def register_backup_handlers(bot):

    @bot.message_handler(commands=["backup"])
    def backup_command(message):

        if not is_admin(message.from_user.id):
            bot.reply_to(message, "⛔ Access Denied.")
            return

        bot.send_message(
            message.chat.id,
            "💾 <b>BITTRADO BACKUP & RECOVERY</b>\n\n"
            "Select an option:",
            reply_markup=backup_keyboard(),
            parse_mode="HTML"
        )

    # ---------- CALLBACK HANDLER ----------

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("backup_")
    )
    def backup_callbacks(call):

        if not is_admin(call.from_user.id):
            bot.answer_callback_query(
                call.id,
                "⛔ Access Denied!",
                show_alert=True
            )
            return

        if call.data == "backup_create":

            bot.answer_callback_query(
                call.id,
                "Creating backup..."
            )

            result = create_backup("manual")

            if result["success"]:

                with open(result["path"], "rb") as backup_file:
                    bot.send_document(
                        call.message.chat.id,
                        backup_file,
                        caption=(
                            "✅ <b>BACKUP CREATED</b>\n\n"
                            f"📁 File: {result['filename']}\n"
                            f"📦 Size: {result['size']} bytes"
                        ),
                        parse_mode="HTML"
                    )

            else:

                bot.send_message(
                    call.message.chat.id,
                    "❌ Backup failed:\n"
                    f"{result['error']}"
                )

        elif call.data == "backup_list":

            backups = get_available_backups()

            if not backups:
                text = "📂 No backup files available."
            else:
                text = "📂 <b>AVAILABLE BACKUPS</b>\n\n"

                for index, backup in enumerate(backups, 1):
                    text += (
                        f"{index}. <code>{backup['filename']}</code>\n"
                        f"📅 {backup['created']}\n"
                        f"📦 {backup['size']} bytes\n\n"
                    )

            bot.edit_message_text(
                text,
                call.message.chat.id,
                call.message.message_id,
                reply_markup=backup_keyboard(),
                parse_mode="HTML"
            )

        elif call.data == "backup_recovery":

            recovery_states[call.from_user.id] = "waiting_file"

            bot.answer_callback_query(call.id)

            bot.send_message(
                call.message.chat.id,
                "♻️ <b>MANUAL DATABASE RECOVERY</b>\n\n"
                "Upload your BITTRADO .db backup file here.\n\n"
                "Only valid SQLite backup files are accepted.\n"
                "Recovery will require confirmation.",
                parse_mode="HTML"
            )

        elif call.data == "backup_confirm":

            backup_path = recovery_states.get(
                call.from_user.id
            )

            if not backup_path or not os.path.isfile(backup_path):
                bot.answer_callback_query(
                    call.id,
                    "Backup file not found!",
                    show_alert=True
                )
                return

            bot.answer_callback_query(
                call.id,
                "Restoring database..."
            )

            result = restore_backup(backup_path)

            recovery_states.pop(call.from_user.id, None)

            if result["success"]:

                bot.send_message(
                    call.message.chat.id,
                    "✅ <b>DATABASE RESTORED</b>\n\n"
                    "Your database has been restored successfully.\n\n"
                    f"Safety backup: {result['safety_backup']}",
                    parse_mode="HTML"
                )

            else:

                bot.send_message(
                    call.message.chat.id,
                    "❌ Recovery failed:\n"
                    f"{result['error']}"
                )

        elif call.data == "backup_cancel":

            recovery_states.pop(call.from_user.id, None)

            bot.answer_callback_query(
                call.id,
                "Recovery cancelled."
            )

            bot.send_message(
                call.message.chat.id,
                "❌ Recovery cancelled."
            )

        elif call.data == "backup_home":

            bot.answer_callback_query(call.id)

            bot.send_message(
                call.message.chat.id,
                "🦅 BITTRADO ADMIN PANEL",
                reply_markup=backup_keyboard()
            )

    # ---------- RECEIVE BACKUP FILE ----------

    @bot.message_handler(content_types=["document"])
    def receive_backup(message):

        user_id = message.from_user.id

        if not is_admin(user_id):
            return

        if recovery_states.get(user_id) != "waiting_file":
            return

        document = message.document

        if not document.file_name.lower().endswith(".db"):
            bot.reply_to(
                message,
                "❌ Please upload a valid .db file."
            )
            return

        if document.file_size > 50 * 1024 * 1024:
            bot.reply_to(
                message,
                "❌ Backup file is too large. Maximum size is 50 MB."
            )
            return

        temp_name = f"recovery_{uuid.uuid4().hex}.db"
        temp_path = os.path.join("backups", temp_name)

        os.makedirs("backups", exist_ok=True)

        try:

            file_info = bot.get_file(document.file_id)
            downloaded_file = bot.download_file(file_info.file_path)

            with open(temp_path, "wb") as backup_file:
                backup_file.write(downloaded_file)

            from utils.backup_manager import validate_backup

            if not validate_backup(temp_path):

                os.remove(temp_path)

                bot.reply_to(
                    message,
                    "❌ Invalid or corrupted database backup."
                )
                return

            recovery_states[user_id] = temp_path

            keyboard = types.InlineKeyboardMarkup()

            keyboard.add(
                types.InlineKeyboardButton(
                    "✅ Confirm Recovery",
                    callback_data="backup_confirm"
                ),
                types.InlineKeyboardButton(
                    "❌ Cancel",
                    callback_data="backup_cancel"
                )
            )

            bot.reply_to(
                message,
                "⚠️ <b>RECOVERY CONFIRMATION</b>\n\n"
                f"File: <code>{document.file_name}</code>\n\n"
                "Restoring will replace the current database.\n"
                "A safety backup will be created first.\n\n"
                "Do you want to continue?",
                reply_markup=keyboard,
                parse_mode="HTML"
            )

        except Exception as error:

            if os.path.exists(temp_path):
                os.remove(temp_path)

            bot.reply_to(
                message,
                f"❌ Could not process backup: {error}"
            )


# ==========================================
# BACKUP HANDLERS READY
# ==========================================

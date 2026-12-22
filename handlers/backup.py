# ==========================================
# BITTRADO - BACKUP & RECOVERY HANDLERS
# ==========================================

import os
import uuid

from telebot import types

from configuration import ADMIN_IDS, BACKUP_DIRECTORY
from utils.backup_manager import (
    create_backup,
    get_available_backups,
    restore_backup,
    validate_backup,
)

recovery_states = {}
MAX_BACKUP_UPLOAD = 50 * 1024 * 1024


def is_admin(user_id):
    return user_id in ADMIN_IDS


def backup_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.add(
        types.InlineKeyboardButton("📥 Manual Backup", callback_data="backup_create"),
        types.InlineKeyboardButton("📂 Available Backups", callback_data="backup_list"),
        types.InlineKeyboardButton("♻️ Manual Recovery", callback_data="backup_recovery"),
        types.InlineKeyboardButton("⬅️ Admin Panel", callback_data="admin_home"),
    )
    return keyboard


def _show_backup_menu(bot, chat_id, message_id=None):
    text = "💾 <b>BITTRADO BACKUP &amp; RECOVERY</b>\n\nSelect an option:"
    if message_id is None:
        bot.send_message(chat_id, text, reply_markup=backup_keyboard(), parse_mode="HTML")
    else:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=backup_keyboard(), parse_mode="HTML")


def register_backup_handlers(bot):
    @bot.message_handler(commands=["backup"])
    def backup_command(message):
        if not is_admin(message.from_user.id):
            bot.reply_to(message, "⛔ Access denied.")
            return
        _show_backup_menu(bot, message.chat.id)

    @bot.callback_query_handler(func=lambda call: bool(call.data) and call.data.startswith("backup_"))
    def backup_callbacks(call):
        if not is_admin(call.from_user.id):
            bot.answer_callback_query(call.id, "⛔ Access denied.", show_alert=True)
            return

        chat_id = call.message.chat.id
        message_id = call.message.message_id

        if call.data == "backup_create":
            bot.answer_callback_query(call.id, "Creating backup…")
            result = create_backup("manual")
            if result.get("success"):
                with open(result["path"], "rb") as backup_file:
                    bot.send_document(
                        chat_id,
                        backup_file,
                        caption=(
                            "✅ <b>BACKUP CREATED</b>\n\n"
                            f"📁 <code>{result['filename']}</code>\n"
                            f"📦 {result['size']:,} bytes"
                        ),
                        parse_mode="HTML",
                    )
                if result.get("warning"):
                    bot.send_message(chat_id, f"⚠️ {result['warning']}")
            else:
                bot.send_message(chat_id, f"❌ Backup failed:\n<code>{result.get('error', 'Unknown error')}</code>", parse_mode="HTML")
            return

        if call.data == "backup_list":
            bot.answer_callback_query(call.id)
            backups = get_available_backups()
            if not backups:
                text = "📂 <b>AVAILABLE BACKUPS</b>\n\nNo backup files found."
            else:
                lines = ["📂 <b>AVAILABLE BACKUPS</b>", ""]
                for index, item in enumerate(backups[:20], 1):
                    status = "✅ Valid" if item["valid"] else "⚠️ Invalid"
                    lines.append(
                        f"{index}. <code>{item['filename']}</code>\n"
                        f"📅 {item['created']} | 📦 {item['size']:,} bytes | {status}"
                    )
                text = "\n\n".join(lines)
            bot.edit_message_text(text, chat_id, message_id, reply_markup=backup_keyboard(), parse_mode="HTML")
            return

        if call.data == "backup_recovery":
            recovery_states[call.from_user.id] = {"status": "waiting_file"}
            bot.answer_callback_query(call.id)
            bot.send_message(
                chat_id,
                "♻️ <b>MANUAL DATABASE RECOVERY</b>\n\n"
                "Upload the BITTRADO <code>.db</code> backup file.\n"
                "The file will be checked for SQLite integrity and required BITTRADO tables.\n"
                "A safety backup is created before restoring.",
                parse_mode="HTML",
            )
            return

        if call.data == "backup_confirm":
            state = recovery_states.get(call.from_user.id, {})
            backup_path = state.get("path") if state.get("status") == "confirm" else None
            if not backup_path or not os.path.isfile(backup_path):
                recovery_states.pop(call.from_user.id, None)
                bot.answer_callback_query(call.id, "Backup file not found. Upload it again.", show_alert=True)
                return
            bot.answer_callback_query(call.id, "Restoring database…")
            result = restore_backup(backup_path)
            recovery_states.pop(call.from_user.id, None)
            try:
                os.remove(backup_path)
            except OSError:
                pass
            if result.get("success"):
                bot.send_message(
                    chat_id,
                    "✅ <b>DATABASE RESTORED</b>\n\n"
                    "The database was restored. Restart the bot process so all modules reopen the database.\n\n"
                    f"Safety backup: <code>{result.get('safety_backup', 'created')}</code>",
                    parse_mode="HTML",
                )
            else:
                bot.send_message(chat_id, f"❌ Recovery failed:\n<code>{result.get('error', 'Unknown error')}</code>", parse_mode="HTML")
            return

        if call.data == "backup_cancel":
            state = recovery_states.pop(call.from_user.id, {})
            path = state.get("path") if isinstance(state, dict) else None
            if path and os.path.isfile(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
            bot.answer_callback_query(call.id, "Recovery cancelled.")
            bot.send_message(chat_id, "❌ Recovery cancelled.")
            return

        bot.answer_callback_query(call.id, "Unknown backup action.", show_alert=True)

    @bot.message_handler(content_types=["document"])
    def receive_backup(message):
        user_id = message.from_user.id
        state = recovery_states.get(user_id, {})
        if not is_admin(user_id) or state.get("status") != "waiting_file":
            return

        document = message.document
        if not document.file_name or not document.file_name.lower().endswith(".db"):
            bot.reply_to(message, "❌ Please upload a .db file.")
            return
        if document.file_size and document.file_size > MAX_BACKUP_UPLOAD:
            bot.reply_to(message, "❌ File too large. Maximum allowed size is 50 MB.")
            return

        os.makedirs(BACKUP_DIRECTORY, exist_ok=True)
        temp_path = os.path.join(BACKUP_DIRECTORY, f"recovery_{uuid.uuid4().hex}.db")
        try:
            file_info = bot.get_file(document.file_id)
            content = bot.download_file(file_info.file_path)
            with open(temp_path, "wb") as output:
                output.write(content)

            if not validate_backup(temp_path):
                os.remove(temp_path)
                bot.reply_to(message, "❌ Invalid backup. It is corrupted or does not contain the required BITTRADO database tables.")
                return

            recovery_states[user_id] = {"status": "confirm", "path": temp_path}
            keyboard = types.InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                types.InlineKeyboardButton("✅ Confirm Recovery", callback_data="backup_confirm"),
                types.InlineKeyboardButton("❌ Cancel", callback_data="backup_cancel"),
            )
            bot.reply_to(
                message,
                "⚠️ <b>RECOVERY CONFIRMATION</b>\n\n"
                f"File: <code>{document.file_name}</code>\n\n"
                "This replaces the current database. A safety backup will be created first.\n"
                "Continue?",
                reply_markup=keyboard,
                parse_mode="HTML",
            )
        except Exception as exc:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            recovery_states[user_id] = {"status": "waiting_file"}
            bot.reply_to(message, f"❌ Could not process backup: {exc}")

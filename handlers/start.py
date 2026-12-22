# ==========================================
# BITTRADO START HANDLER
# ==========================================

from telebot import types

from database.database import save_user


def register_start_handlers(bot):

    @bot.message_handler(commands=["start"])
    def start_command(message):

        user = message.from_user

        # Save user in database
        save_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name
        )

        keyboard = types.InlineKeyboardMarkup()

        channel_button = types.InlineKeyboardButton(
            "📢 Join BITTRADO Channel",
            url="https://t.me/BitTrado"
        )

        keyboard.add(channel_button)

        welcome_text = (
            "🦅 <b>WELCOME TO BITTRADO</b>\n\n"
            "Your destination for global financial "
            "and cryptocurrency market updates.\n\n"
            "📊 Crypto Market\n"
            "🥇 Gold & Silver\n"
            "📈 Stock Market\n"
            "🌍 Global Financial News\n\n"
            "Stay informed. Stay updated."
        )

        bot.send_message(
            message.chat.id,
            welcome_text,
            parse_mode="HTML",
            reply_markup=keyboard
        )

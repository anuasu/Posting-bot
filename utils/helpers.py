# ==========================================
# BITTRADO COMMON HELPERS
# ==========================================

import re

from datetime import datetime
from pytz import timezone

from configuration import TIMEZONE, ADMIN_IDS


def get_current_time():
    return datetime.now(
        timezone(TIMEZONE)
    )


def format_datetime(value):

    if not value:
        return "Not Available"

    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return value

    return value.strftime(
        "%d %b %Y | %I:%M %p"
    )


def clean_text(text):

    if not text:
        return ""

    text = re.sub(
        r"<[^>]*>",
        "",
        str(text)
    )

    return text.strip()


def is_admin(user_id):

    return user_id in ADMIN_IDS


def format_number(number):

    try:
        return f"{int(number):,}"
    except (TypeError, ValueError):
        return "0"


def shorten_text(text, limit=100):

    text = clean_text(text)

    if len(text) <= limit:
        return text

    return text[:limit - 3] + "..."

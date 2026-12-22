# ==========================================
# BITTRADO SMART CAPTION GENERATOR
# ==========================================

import html
import re

from html.parser import HTMLParser
from datetime import datetime

from configuration import (
    BOT_NAME,
    CHANNEL_USERNAME,
    DEFAULT_LANGUAGE,
    INDIAN_NEWS_LANGUAGE,
    INTERNATIONAL_NEWS_LANGUAGE,
)


# ==========================================
# HTML CLEANER
# ==========================================

class CleanHTMLParser(HTMLParser):

    def __init__(self):

        super().__init__()

        self.text_parts = []
        self.skip_content = False

    def handle_starttag(self, tag, attrs):

        tag = tag.lower()

        if tag in ("script", "style"):
            self.skip_content = True
            return

        if tag in ("p", "div", "br", "li"):
            self.text_parts.append("\n")

    def handle_endtag(self, tag):

        tag = tag.lower()

        if tag in ("script", "style"):
            self.skip_content = False
            return

        if tag in ("p", "div", "li"):
            self.text_parts.append("\n")

    def handle_data(self, data):

        if not self.skip_content:

            text = data.strip()

            if text:
                self.text_parts.append(text)


# ==========================================
# CLEAN DESCRIPTION
# ==========================================

def clean_description(description):

    if not description:
        return ""

    description = html.unescape(
        str(description)
    )

    parser = CleanHTMLParser()

    try:

        parser.feed(description)
        parser.close()

        cleaned_text = " ".join(
            parser.text_parts
        )

    except Exception:

        cleaned_text = re.sub(
            r"<[^>]+>",
            " ",
            description
        )

    cleaned_text = re.sub(
        r"\s+",
        " ",
        cleaned_text
    )

    return cleaned_text.strip()


# ==========================================
# LANGUAGE SELECTION
# ==========================================

def get_news_language(item):

    category = item.get(
        "category", ""
    )

    if category == "Indian Crypto News":

        return INDIAN_NEWS_LANGUAGE

    return INTERNATIONAL_NEWS_LANGUAGE or DEFAULT_LANGUAGE


# ==========================================
# SAFE DATE FORMAT
# ==========================================

def format_published_date(published_at):

    if not isinstance(published_at, datetime):

        return "Time unavailable"

    return published_at.strftime(
        "%d %b %Y | %I:%M %p UTC"
    )


# ==========================================
# GENERATE CAPTION
# ==========================================

def generate_caption(item):

    # News title
    title = html.escape(
        str(item.get("title") or "Market Update")
    )

    # News description
    description = clean_description(
        item.get("description", "")
    )

    description = html.escape(
        description[:500]
    )

    # Category
    category = html.escape(
        str(item.get("category") or "Market News")
    )

    # Source name
    source_name = html.escape(
        str(item.get("source_name") or "Unknown Source")
    )

    # Source URL
    source_url = str(
        item.get("source_url") or ""
    ).strip()

    # Escape URL for HTML attribute
    source_url = html.escape(
        source_url,
        quote=True
    )

    # Published date
    published_text = format_published_date(
        item.get("published_at")
    )

    # Language
    language = get_news_language(
        item
    )

    # Header
    caption = (
        f"🦅 <b>{html.escape(BOT_NAME)} | MARKET UPDATE</b>\n\n"
        f"📌 <b>{category}</b>\n\n"
        f"<b>{title}</b>\n\n"
    )

    # Description
    if description:

        caption += (
            f"{description}\n\n"
        )

    # Date and source
    caption += (
        f"🕒 <i>{published_text}</i>\n"
        f"📰 Source: {source_name}\n"
    )

    # Original report link
    if source_url:

        caption += (
            f"🔗 <a href=\"{source_url}\">"
            f"Read Original Report</a>\n\n"
        )

    # Footer
    caption += (
        f"━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>For informational purposes only. "
        f"Not financial advice.</i>\n"
        f"@TradeTheCoin"
    )

    return caption


# ==========================================
# CAPTION GENERATOR READY
# ==========================================

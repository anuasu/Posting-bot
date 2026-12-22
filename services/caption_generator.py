# ==========================================
# BITTRADO - SMART CAPTION GENERATOR
# Translation is performed through Google Translate via deep-translator.
# ==========================================

import html
import re
from functools import lru_cache
from html.parser import HTMLParser
from datetime import datetime

from configuration import (
    BOT_NAME,
    CHANNEL_USERNAME,
    DEFAULT_LANGUAGE,
    INDIAN_NEWS_LANGUAGE,
    INTERNATIONAL_NEWS_LANGUAGE,
)

try:
    from deep_translator import GoogleTranslator
except ImportError:
    GoogleTranslator = None

try:
    from indic_transliteration import sanscript
    from indic_transliteration.sanscript import transliterate
except ImportError:
    sanscript = None
    transliterate = None


class CleanHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_content = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in ("script", "style"):
            self.skip_content = True
        elif tag in ("p", "div", "br", "li"):
            self.text_parts.append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("script", "style"):
            self.skip_content = False
        elif tag in ("p", "div", "li"):
            self.text_parts.append(" ")

    def handle_data(self, data):
        if not self.skip_content and data.strip():
            self.text_parts.append(data.strip())


def clean_description(description):
    if not description:
        return ""
    raw = html.unescape(str(description))
    parser = CleanHTMLParser()
    try:
        parser.feed(raw)
        parser.close()
        text = " ".join(parser.text_parts)
    except Exception:
        text = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", text).strip()


@lru_cache(maxsize=1000)
def _translate_cached(text, target):
    if not text or not text.strip() or GoogleTranslator is None:
        return text
    try:
        return GoogleTranslator(source="auto", target=target).translate(text)
    except Exception:
        return text


def _to_hinglish(text):
    """Translate to Hindi, then romanize Devanagari to Latin-script Hinglish."""
    if not text:
        return text
    hindi_text = _translate_cached(text, "hi")
    if transliterate is None or sanscript is None:
        # Keep translated Hindi if the optional transliteration package is absent.
        return hindi_text
    try:
        return transliterate(hindi_text, sanscript.DEVANAGARI, sanscript.ITRANS)
    except Exception:
        return hindi_text


def get_news_language(item):
    if item.get("category") == "Indian Crypto News":
        return INDIAN_NEWS_LANGUAGE or "Hinglish"
    return INTERNATIONAL_NEWS_LANGUAGE or DEFAULT_LANGUAGE or "English"


def translate_news_text(text, language):
    if not text:
        return ""
    language_key = (language or "English").strip().lower()
    if language_key == "hinglish":
        return _to_hinglish(text)
    if language_key == "english":
        return _translate_cached(text, "en")
    return text


def format_published_date(published_at):
    if not isinstance(published_at, datetime):
        return "Time unavailable"
    return published_at.strftime("%d %b %Y | %I:%M %p %Z")


def generate_caption(item):
    language = get_news_language(item)
    raw_title = str(item.get("title") or "Market Update")
    raw_description = clean_description(item.get("description", ""))

    # Translate the title and description separately so source metadata remains unchanged.
    title = translate_news_text(raw_title, language)
    description = translate_news_text(raw_description[:1200], language)

    title = html.escape(str(title or raw_title))
    description = html.escape(str(description or "")[:500])
    category = html.escape(str(item.get("category") or "Market News"))
    source_name = html.escape(str(item.get("source_name") or "Unknown Source"))
    source_url = html.escape(str(item.get("source_url") or "").strip(), quote=True)
    published_text = format_published_date(item.get("published_at"))

    caption = (
        f"🦅 <b>{html.escape(BOT_NAME)} | MARKET UPDATE</b>\n\n"
        f"📌 <b>{category}</b>\n\n"
        f"<b>{title}</b>\n\n"
    )
    if description:
        caption += f"{description}\n\n"
    caption += f"🕒 <i>{html.escape(published_text)}</i>\n📰 Source: {source_name}\n"
    if source_url:
        caption += f'🔗 <a href="{source_url}">Read Original Report</a>\n\n'
    caption += (
        "━━━━━━━━━━━━━━━━━━\n"
        "⚠️ <i>For informational purposes only. Not financial advice.</i>\n"
        f"{html.escape(CHANNEL_USERNAME)}"
    )
    return caption

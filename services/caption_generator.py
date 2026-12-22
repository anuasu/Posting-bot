# ==========================================
# BITTRADO CAPTION GENERATOR
# ==========================================

import html
from html.parser import HTMLParser

from configuration import BOT_NAME


class CleanHTMLParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_content = False

    def handle_starttag(self, tag, attrs):

        if tag.lower() in ("img", "script", "style"):
            self.skip_content = True

        elif tag.lower() in ("p", "div", "br", "li"):
            self.text_parts.append("\n")

    def handle_endtag(self, tag):

        if tag.lower() in ("script", "style"):
            self.skip_content = False

        elif tag.lower() in ("p", "div", "li"):
            self.text_parts.append("\n")

    def handle_data(self, data):

        if not self.skip_content:
            text = data.strip()

            if text:
                self.text_parts.append(text)


def clean_description(description):

    if not description:
        return ""

    # Decode escaped HTML
    description = html.unescape(description)

    parser = CleanHTMLParser()

    try:
        parser.feed(description)
        parser.close()

        cleaned_text = " ".join(parser.text_parts)

    except Exception:
        cleaned_text = description

    # Remove extra spaces
    cleaned_text = " ".join(cleaned_text.split())

    # Escape Telegram HTML special characters
    return html.escape(cleaned_text.strip())


def generate_caption(item):

    # News title
    title = html.escape(
        item.get("title") or "Market Update"
    )

    # Clean news description
    description = clean_description(
        item.get("description", "")
    )

    # News category
    category = html.escape(
        item.get("category") or "Market News"
    )

    # Source name
    source_name = html.escape(
        item.get("source_name") or "Unknown Source"
    )

    # Source URL
    source_url = html.escape(
        item.get("source_url") or "",
        quote=True
    )

    # Published date and time
    published_at = item.get("published_at")

    if published_at:
        published_text = published_at.strftime(
            "%d %b %Y | %I:%M %p UTC"
        )
    else:
        published_text = "Time unavailable"

    # Description length limit
    description = description[:500]

    # Caption header
    caption = (
        f"🦅 <b>{BOT_NAME} | MARKET UPDATE</b>\n\n"
        f"📌 <b>{category}</b>\n\n"
        f"<b>{title}</b>\n\n"
    )

    # Add description
    if description:
        caption += f"{description}\n\n"

    # Add date and source
    caption += (
        f"🕒 <i>{published_text}</i>\n"
        f"📰 Source: {source_name}\n"
    )

    # Hidden clickable source link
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

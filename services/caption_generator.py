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

    def handle_data(self, data):
        text = data.strip()

        if text:
            self.text_parts.append(text)


def clean_description(description):

    if not description:
        return ""

    parser = CleanHTMLParser()

    try:
        parser.feed(description)
        parser.close()

        cleaned_text = " ".join(parser.text_parts)

    except Exception:
        cleaned_text = description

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

    # Add source link and footer
    caption += (
        f"🕒 <i>{published_text}</i>\n"
        f"📰 Source: {source_name}\n"
    )

    if source_url:
        caption += (
            f"🔗 <a href=\"{source_url}\">"
            f"Read Original Report</a>\n\n"
        )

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

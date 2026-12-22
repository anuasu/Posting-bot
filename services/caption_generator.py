# ==========================================
# BITTRADO CAPTION GENERATOR
# ==========================================

import html
from configuration import BOT_NAME


def generate_caption(item):

    title = html.escape(item.get("title", "Market Update"))
    description = html.escape(
        item.get("description", "").strip()
    )

    category = html.escape(
        item.get("category", "Market News")
    )

    source_name = html.escape(
        item.get("source_name", "Unknown Source")
    )

    source_url = html.escape(
        item.get("source_url", ""),
        quote=True
    )

    published_at = item.get("published_at")

    if published_at:
        published_text = published_at.strftime(
            "%d %b %Y | %I:%M %p UTC"
        )
    else:
        published_text = "Time unavailable"

    if description:
        description = description[:500]

    caption = (
        f"🦅 <b>{BOT_NAME} | MARKET UPDATE</b>\n\n"
        f"📌 <b>{category}</b>\n\n"
        f"<b>{title}</b>\n\n"
    )

    if description:
        caption += f"{description}\n\n"

    caption += (
        f"🕒 <i>{published_text}</i>\n"
        f"📰 Source: {source_name}\n"
        f"🔗 <a href=\"{source_url}\">Read Original Report</a>\n\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>For informational purposes only. "
        f"Not financial advice.</i>\n"
        f"@BitTrado"
    )

    return caption

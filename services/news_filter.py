# ==========================================
# BITTRADO SMART NEWS FILTER
# ==========================================

import re

from datetime import datetime, timedelta, timezone

from database.database import (
    is_news_duplicate,
    save_news_cache
)


# ==========================================
# SETTINGS
# ==========================================

MAX_NEWS_AGE_HOURS = 24
MAX_FUTURE_MINUTES = 5
MIN_TITLE_LENGTH = 15
MAX_TITLE_LENGTH = 250
MIN_DESCRIPTION_LENGTH = 20


# ==========================================
# CATEGORY VALIDATION
# ==========================================

ALLOWED_CATEGORIES = {
    "Bitcoin",
    "Ethereum",
    "Solana",
    "Altcoins",
    "Indian Crypto News",
    "Gold & Silver",
    "Stock Market",
    "Global Financial News",
    "Trading & Market Updates",
}


# ==========================================
# CLEAN TEXT
# ==========================================

def clean_text(text):

    if not isinstance(text, str):
        return ""

    text = re.sub(
        r"<[^>]+>",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ==========================================
# DATE VALIDATION
# ==========================================

def is_fresh_news(published_at):

    if not isinstance(published_at, datetime):
        return False

    now = datetime.now(timezone.utc)

    if published_at.tzinfo is None:

        published_at = published_at.replace(
            tzinfo=timezone.utc
        )

    published_at = published_at.astimezone(
        timezone.utc
    )

    age = now - published_at

    return (
        timedelta(
            minutes=-MAX_FUTURE_MINUTES
        )
        <= age
        <= timedelta(
            hours=MAX_NEWS_AGE_HOURS
        )
    )


# ==========================================
# URL VALIDATION
# ==========================================

def is_valid_url(source_url):

    if not isinstance(source_url, str):
        return False

    return source_url.startswith(
        ("https://", "http://")
    )


# ==========================================
# NEWS QUALITY CHECK
# ==========================================

def is_quality_news(item):

    title = clean_text(
        item.get("title", "")
    )

    description = clean_text(
        item.get("description", "")
    )

    if len(title) < MIN_TITLE_LENGTH:
        return False

    if len(title) > MAX_TITLE_LENGTH:
        return False

    # Reject obvious empty or placeholder content
    invalid_titles = {
        "untitled",
        "no title",
        "breaking news",
        "latest news",
    }

    if title.lower() in invalid_titles:
        return False

    if description and len(description) < MIN_DESCRIPTION_LENGTH:
        return False

    return True


# ==========================================
# CATEGORY CHECK
# ==========================================

def is_valid_category(item):

    category = item.get("category")

    return category in ALLOWED_CATEGORIES


# ==========================================
# COMPLETE NEWS VALIDATION
# ==========================================

def is_valid_news(item):

    if not isinstance(item, dict):
        return False

    title = clean_text(
        item.get("title", "")
    )

    source_url = item.get(
        "source_url", ""
    )

    news_hash = item.get(
        "news_hash"
    )

    if not title or not source_url or not news_hash:
        return False

    if not is_valid_url(source_url):
        return False

    if not is_quality_news(item):
        return False

    if not is_valid_category(item):
        return False

    published_at = item.get(
        "published_at"
    )

    if not is_fresh_news(published_at):
        return False

    return True


# ==========================================
# FILTER NEWS
# ==========================================

def filter_news(news_items):

    filtered_news = []

    for item in news_items:

        try:

            if not is_valid_news(item):
                continue

            news_hash = item["news_hash"]

            if is_news_duplicate(news_hash):
                continue

            filtered_news.append(item)

        except Exception as error:

            print(
                f"[NEWS FILTER ERROR] {error}"
            )

            continue

    print(
        f"[BITTRADO FILTER] "
        f"{len(filtered_news)} valid news items."
    )

    return filtered_news


# ==========================================
# MARK NEWS AS PROCESSED
# ==========================================

def mark_news_as_processed(item):

    try:

        return save_news_cache(
            news_hash=item["news_hash"],
            title=item["title"],
            source_url=item["source_url"]
        )

    except Exception as error:

        print(
            f"[NEWS CACHE ERROR] {error}"
        )

        return False

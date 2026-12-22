# ==========================================
# BITTRADO NEWS FILTER
# ==========================================

from datetime import datetime, timedelta, timezone

from database.database import (
    is_news_duplicate,
    save_news_cache
)


MAX_NEWS_AGE_HOURS = 24


def is_fresh_news(published_at):

    now = datetime.now(timezone.utc)

    if published_at.tzinfo is None:
        published_at = published_at.replace(
            tzinfo=timezone.utc
        )

    age = now - published_at

    return timedelta(0) <= age <= timedelta(
        hours=MAX_NEWS_AGE_HOURS
    )


def is_valid_news(item):

    title = item.get("title", "").strip()
    source_url = item.get("source_url", "").strip()
    news_hash = item.get("news_hash")

    if not title or not source_url or not news_hash:
        return False

    if len(title) < 15:
        return False

    if not source_url.startswith(("https://", "http://")):
        return False

    if not is_fresh_news(item["published_at"]):
        return False

    return True


def filter_news(news_items):

    filtered_news = []

    for item in news_items:

        if not is_valid_news(item):
            continue

        news_hash = item["news_hash"]

        if is_news_duplicate(news_hash):
            continue

        filtered_news.append(item)

    return filtered_news


def mark_news_as_processed(item):

    return save_news_cache(
        news_hash=item["news_hash"],
        title=item["title"],
        source_url=item["source_url"]
    )

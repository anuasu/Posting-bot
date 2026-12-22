# ==========================================
# BITTRADO NEWS FETCHER
# ==========================================

import feedparser
import hashlib
import requests

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


NEWS_FEEDS = {
    "Bitcoin": [
        "https://www.coindesk.com/arc/outboundfeeds/rss/",
    ],

    "Ethereum": [
        "https://decrypt.co/feed",
    ],

    "Solana": [
        "https://cointelegraph.com/rss",
    ],

    "Altcoins": [
        "https://www.theblock.co/rss.xml",
    ],

    "Indian Crypto News": [
        "https://economictimes.indiatimes.com/markets/cryptocurrency/rssfeeds/cryptocurrency.cms",
    ],

    "Gold & Silver": [
        "https://www.moneycontrol.com/rss/commodity.xml",
    ],

    "Stock Market": [
        "https://www.moneycontrol.com/rss/marketreports.xml",
    ],

    "Global Financial News": [
        "https://feeds.reuters.com/reuters/businessNews",
    ],

    "Trading & Market Updates": [
        "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    ],
}


def get_news_hash(title, source_url):
    raw = f"{title.lower().strip()}|{source_url.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def parse_published_date(entry):

    published = entry.get("published")

    if not published:
        return datetime.now(timezone.utc)

    try:
        return parsedate_to_datetime(published)
    except Exception:
        return datetime.now(timezone.utc)


def fetch_feed(category, feed_url):

    news_items = []

    try:
        response = requests.get(
            feed_url,
            timeout=20,
            headers={
                "User-Agent": "BITTRADO-NewsBot/1.0"
            }
        )

        response.raise_for_status()

        feed = feedparser.parse(response.content)

        for entry in feed.entries[:15]:

            title = entry.get("title", "").strip()
            source_url = entry.get("link", "").strip()
            description = entry.get("summary", "").strip()

            if not title or not source_url:
                continue

            news_items.append({
                "title": title,
                "description": description,
                "source_url": source_url,
                "source_name": feed.feed.get(
                    "title", "Unknown Source"
                ),
                "category": category,
                "published_at": parse_published_date(entry),
                "news_hash": get_news_hash(
                    title,
                    source_url
                ),
            })

    except Exception as error:
        print(
            f"[NEWS FETCH ERROR] {category}: {error}"
        )

    return news_items


def fetch_all_news():

    all_news = []

    for category, feeds in NEWS_FEEDS.items():

        for feed_url in feeds:

            news = fetch_feed(
                category,
                feed_url
            )

            all_news.extend(news)

    # Remove duplicate entries within this fetch
    unique_news = {}
    for item in all_news:
        unique_news[item["news_hash"]] = item

    return list(unique_news.values())

# ==========================================
# BITTRADO SMART NEWS FETCHER
# ==========================================

import feedparser
import hashlib
import requests
import re

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse


# ==========================================
# RSS NEWS SOURCES
# ==========================================

NEWS_FEEDS = {

    "Bitcoin": [
        "https://www.coindesk.com/arc/outboundfeeds/rss/",
        "https://bitcoinmagazine.com/.rss/full/",
    ],

    "Ethereum": [
        "https://decrypt.co/feed",
        "https://blog.ethereum.org/feed.xml",
    ],

    "Solana": [
        "https://solana.com/news/rss.xml",
    ],

    "Altcoins": [
        "https://www.theblock.co/rss.xml",
        "https://cointelegraph.com/rss",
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
        "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    ],
}


# ==========================================
# SMART CATEGORY KEYWORDS
# ==========================================

CATEGORY_KEYWORDS = {

    "Bitcoin": [
        "bitcoin", "btc", "satoshi",
        "bitcoin etf", "bitcoin mining",
        "bitcoin wallet", "bitcoin network"
    ],

    "Ethereum": [
        "ethereum", "ether", "eth",
        "vitalik", "ethereum network",
        "ethereum etf", "ether staking"
    ],

    "Solana": [
        "solana", "sol", "solana blockchain",
        "solana network", "solana ecosystem"
    ],

    "Altcoins": [
        "altcoin", "xrp", "ripple",
        "dogecoin", "doge", "cardano",
        "ada", "litecoin", "ltc",
        "shiba inu", "avax", "polkadot"
    ],

    "Indian Crypto News": [
        "india crypto", "indian crypto",
        "crypto india", "cryptocurrency india",
        "indian crypto exchange",
        "wazirx", "coindcx", "fiU india"
    ],

    "Gold & Silver": [
        "gold price", "silver price",
        "gold market", "silver market",
        "bullion", "precious metals"
    ],

    "Stock Market": [
        "stock market", "shares",
        "nifty", "sensex", "nasdaq",
        "dow jones", "s&p 500",
        "equity market", "stock exchange"
    ],

    "Global Financial News": [
        "global economy", "inflation",
        "interest rates", "federal reserve",
        "central bank", "gdp",
        "economic growth", "recession"
    ],

    "Trading & Market Updates": [
        "trading", "market analysis",
        "market update", "market trend",
        "price prediction", "technical analysis",
        "bullish", "bearish", "market volatility"
    ],
}


# ==========================================
# NEWS HASH
# ==========================================

def get_news_hash(title, source_url):

    raw = f"{title.lower().strip()}|{source_url.strip()}"

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


# ==========================================
# DATE PARSER
# ==========================================

def parse_published_date(entry):

    published = (
        entry.get("published")
        or entry.get("updated")
    )

    if not published:
        return None

    try:

        date = parsedate_to_datetime(published)

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        return date.astimezone(timezone.utc)

    except Exception:

        try:

            date = datetime.fromisoformat(
                published.replace("Z", "+00:00")
            )

            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)

            return date.astimezone(timezone.utc)

        except Exception:
            return None


# ==========================================
# SMART CATEGORY DETECTION
# ==========================================

def detect_category(title, description, default_category):

    text = f"{title} {description}".lower()

    scores = {}

    for category, keywords in CATEGORY_KEYWORDS.items():

        score = 0

        for keyword in keywords:

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(keyword.lower())
                + r"(?![a-z0-9])"
            )

            if re.search(pattern, text):
                score += 1

        if score > 0:
            scores[category] = score

    if scores:

        return max(
            scores,
            key=scores.get
        )

    return default_category


# ==========================================
# URL VALIDATION
# ==========================================

def is_valid_url(url):

    try:

        parsed = urlparse(url)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.netloc)
        )

    except Exception:
        return False


# ==========================================
# FETCH SINGLE RSS FEED
# ==========================================

def fetch_feed(category, feed_url):

    news_items = []

    try:

        response = requests.get(
            feed_url,
            timeout=20,
            headers={
                "User-Agent": "BITTRADO-NewsBot/2.0"
            }
        )

        response.raise_for_status()

        feed = feedparser.parse(
            response.content
        )

        if feed.bozo and not feed.entries:
            return news_items

        source_name = feed.feed.get(
            "title",
            "Unknown Source"
        )

        for entry in feed.entries[:20]:

            title = entry.get(
                "title", ""
            ).strip()

            source_url = entry.get(
                "link", ""
            ).strip()

            description = entry.get(
                "summary", ""
            ).strip()

            if not title or not source_url:
                continue

            if not is_valid_url(source_url):
                continue

            published_at = parse_published_date(
                entry
            )

            # Reject entries without a valid date
            if published_at is None:
                continue

            detected_category = detect_category(
                title,
                description,
                category
            )

            news_items.append({

                "title": title,

                "description": description,

                "source_url": source_url,

                "source_name": source_name,

                "category": detected_category,

                "published_at": published_at,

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


# ==========================================
# FETCH ALL NEWS
# ==========================================

def fetch_all_news():

    all_news = []

    for category, feeds in NEWS_FEEDS.items():

        for feed_url in feeds:

            news = fetch_feed(
                category,
                feed_url
            )

            all_news.extend(news)

    # Remove exact duplicates
    unique_news = {}

    for item in all_news:

        unique_news[item["news_hash"]] = item

    result = list(
        unique_news.values()
    )

    # Newest news first
    result.sort(
        key=lambda x: x["published_at"],
        reverse=True
    )

    print(
        f"[BITTRADO] Fetched {len(result)} unique news items."
    )

    return result

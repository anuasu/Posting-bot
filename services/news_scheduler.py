# ==========================================
# BITTRADO NEWS SCHEDULER
# INSTANT & CONTROLLED PUBLISHING
# ==========================================

import logging

from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from pytz import timezone

from configuration import (
    TIMEZONE,
    NEWS_CHECK_INTERVAL,
    MIN_POST_INTERVAL,
    MAX_POSTS_PER_DAY,
    BACKUP_ENABLED,
    AUTOMATIC_BACKUP_TIME,
)

from database.database import get_today_posts

from services.news_fetcher import fetch_all_news
from services.news_filter import (
    filter_news,
    mark_news_as_processed,
)

from services.caption_generator import generate_caption

from utils.backup_manager import create_backup
from utils.publisher import publish_news


logger = logging.getLogger(__name__)

local_timezone = timezone(TIMEZONE)

scheduler = BackgroundScheduler(
    timezone=local_timezone
)


# ---------- POST LIMIT CHECK ----------

def can_publish_now():

    posts = get_today_posts()

    # Daily post limit
    if len(posts) >= MAX_POSTS_PER_DAY:
        logger.info("Daily post limit reached.")
        return False

    # Minimum post interval
    if MIN_POST_INTERVAL <= 0 or not posts:
        return True

    latest_post = max(
        posts,
        key=lambda post: str(post["published_at"])
    )

    latest_time = datetime.fromisoformat(
        latest_post["published_at"]
    )

    if latest_time.tzinfo is None:
        latest_time = local_timezone.localize(
            latest_time
        )

    current_time = datetime.now(local_timezone)

    next_allowed_time = latest_time + timedelta(
        minutes=MIN_POST_INTERVAL
    )

    return current_time >= next_allowed_time


# ---------- NEWS CHECK & PUBLISH ----------

def check_and_publish_news(bot=None):

    try:

        logger.info("Checking for fresh news...")

        news_items = fetch_all_news()

        filtered_items = filter_news(news_items)

        if not filtered_items:
            logger.info("No new relevant news found.")
            return

        if not can_publish_now():
            logger.info("Publishing interval or daily limit reached.")
            return

        # Latest news first
        filtered_items.sort(
            key=lambda item: item["published_at"],
            reverse=True
        )

        # Only ONE news per execution
        item = filtered_items[0]

        caption = generate_caption(item)

        result = publish_news(
            title=item["title"],
            caption=caption,
            category=item["category"],
            source_name=item["source_name"],
            source_url=item["source_url"],
            image_url=None,
            language="English",
        )

        if result.get("success"):

            mark_news_as_processed(item)

            logger.info(
                "Successfully published: %s",
                item["title"]
            )

        else:

            logger.error(
                "Publishing failed: %s",
                result.get("error")
            )

    except Exception:

        logger.exception(
            "Automatic news check failed."
        )


# ---------- DAILY BACKUP ----------

def run_daily_backup():

    if not BACKUP_ENABLED:
        return

    try:

        result = create_backup(
            backup_type="automatic"
        )

        logger.info(
            "Daily backup result: %s",
            result
        )

    except Exception:

        logger.exception(
            "Automatic backup failed."
        )


# ---------- START SCHEDULER ----------

def start_scheduler(bot):

    if scheduler.running:
        return

    # Immediate first news check
    scheduler.add_job(
        check_and_publish_news,
        trigger="date",
        args=[bot],
        run_date=datetime.now(local_timezone),
        id="initial_news_check",
        max_instances=1,
    )

    # Regular news checking
    scheduler.add_job(
        check_and_publish_news,
        trigger="interval",
        minutes=NEWS_CHECK_INTERVAL,
        args=[bot],
        id="news_check",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    # Daily automatic backup
    if BACKUP_ENABLED:

        hour, minute = map(
            int,
            AUTOMATIC_BACKUP_TIME.split(":")
        )

        scheduler.add_job(
            run_daily_backup,
            trigger="cron",
            hour=hour,
            minute=minute,
            id="daily_backup",
            replace_existing=True,
            max_instances=1,
        )

    scheduler.start()

    logger.info(
        "BITTRADO scheduler started at %s",
        datetime.now(local_timezone)
    )

# ==========================================
# BITTRADO NEWS SCHEDULER
# SMART & CONTROLLED PUBLISHING
# ==========================================

import logging
import threading

from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from pytz import timezone

from configuration import (
    BOT_ENABLED,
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


# ==========================================
# LOGGER & SCHEDULER
# ==========================================

logger = logging.getLogger(__name__)

local_timezone = timezone(TIMEZONE)

scheduler = BackgroundScheduler(
    timezone=local_timezone
)

# Prevent overlapping news checks
news_check_lock = threading.Lock()


# ==========================================
# SAFE DATE PARSER
# ==========================================

def parse_post_date(value):

    if isinstance(value, datetime):

        post_time = value

    elif isinstance(value, str):

        try:

            post_time = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        except ValueError:

            logger.error(
                "Invalid post date: %s",
                value
            )

            return None

    else:

        return None

    if post_time.tzinfo is None:

        post_time = local_timezone.localize(
            post_time
        )

    return post_time.astimezone(
        local_timezone
    )


# ==========================================
# POST LIMIT CHECK
# ==========================================

def can_publish_now():

    try:

        posts = get_today_posts()

        if len(posts) >= MAX_POSTS_PER_DAY:

            logger.info(
                "Daily post limit reached."
            )

            return False

        if not posts:
            return True

        if MIN_POST_INTERVAL <= 0:
            return True

        valid_dates = []

        for post in posts:

            post_time = parse_post_date(
                post.get("published_at")
            )

            if post_time:
                valid_dates.append(post_time)

        if not valid_dates:

            logger.warning(
                "Could not determine latest post time."
            )

            return False

        latest_time = max(valid_dates)

        current_time = datetime.now(
            local_timezone
        )

        next_allowed_time = (
            latest_time
            + timedelta(minutes=MIN_POST_INTERVAL)
        )

        if current_time < next_allowed_time:

            logger.info(
                "Next post allowed at %s",
                next_allowed_time
            )

            return False

        return True

    except Exception:

        logger.exception(
            "Post limit check failed."
        )

        return False


# ==========================================
# NEWS CHECK & PUBLISH
# ==========================================

def check_and_publish_news(bot=None):

    if not BOT_ENABLED:

        logger.info(
            "BITTRADO automatic publishing is disabled."
        )

        return

    # Prevent simultaneous executions
    if not news_check_lock.acquire(
        blocking=False
    ):

        logger.info(
            "Previous news check is still running."
        )

        return

    try:

        logger.info(
            "Checking for fresh news..."
        )

        # Fetch news
        news_items = fetch_all_news()

        if not news_items:

            logger.info(
                "No news fetched from RSS sources."
            )

            return

        # Filter news
        filtered_items = filter_news(
            news_items
        )

        if not filtered_items:

            logger.info(
                "No new relevant news found."
            )

            return

        # Check publishing limits
        if not can_publish_now():

            logger.info(
                "Publishing interval or daily limit reached."
            )

            return

        # Latest news first
        filtered_items.sort(
            key=lambda item: item["published_at"],
            reverse=True
        )

        # Publish only one news per execution
        item = filtered_items[0]

        # Generate caption
        caption = generate_caption(
            item
        )

        if not caption:

            logger.error(
                "Caption generation failed."
            )

            return

        # Publish news
        result = publish_news(

            title=item["title"],

            caption=caption,

            category=item["category"],

            source_name=item["source_name"],

            source_url=item["source_url"],

            image_url=None,

            language="English",

        )

        if result and result.get("success"):

            # Save processed news
            cache_saved = mark_news_as_processed(
                item
            )

            if not cache_saved:

                logger.error(
                    "Telegram post succeeded, but news cache could not be saved. "
                    "Duplicate posting may occur."
                )

            logger.info(
                "Successfully published: %s",
                item["title"]
            )

        else:

            error = (
                result.get("error")
                if result
                else "Unknown publishing error"
            )

            logger.error(
                "Publishing failed: %s",
                error
            )

    except Exception:

        logger.exception(
            "Automatic news check failed."
        )

    finally:

        news_check_lock.release()


# ==========================================
# DAILY AUTOMATIC BACKUP
# ==========================================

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


# ==========================================
# START SCHEDULER
# ==========================================

def start_scheduler(bot):

    if scheduler.running:

        logger.info(
            "Scheduler is already running."
        )

        return

    # Immediate first news check
    scheduler.add_job(

        check_and_publish_news,

        trigger="date",

        args=[bot],

        run_date=datetime.now(
            local_timezone
        ),

        id="initial_news_check",

        max_instances=1,

    )

    # Regular news checking
    scheduler.add_job(

        check_and_publish_news,

        trigger="interval",

        minutes=max(1, NEWS_CHECK_INTERVAL),

        args=[bot],

        id="news_check",

        replace_existing=True,

        max_instances=1,

        coalesce=True,

        misfire_grace_time=60,

    )

    # Daily automatic backup
    if BACKUP_ENABLED:

        try:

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

        except (ValueError, AttributeError):

            logger.exception(
                "Invalid automatic backup time."
            )

    scheduler.start()

    logger.info(
        "BITTRADO scheduler started at %s",
        datetime.now(local_timezone)
    )


# ==========================================
# STOP SCHEDULER
# ==========================================

def stop_scheduler():

    if scheduler.running:

        scheduler.shutdown(
            wait=False
        )

        logger.info(
            "BITTRADO scheduler stopped."
        )

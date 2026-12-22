# ==========================================
# BITTRADO NEWS SCHEDULER
# ==========================================

import logging

from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from pytz import timezone

from configuration import (
    TIMEZONE,
    NEWS_CHECK_INTERVAL,
    BACKUP_ENABLED,
    AUTOMATIC_BACKUP_TIME,
)

from services.news_fetcher import fetch_all_news
from services.news_filter import (
    filter_news,
    mark_news_as_processed,
)

from services.caption_generator import generate_caption
from utils.backup_manager import create_backup


logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(
    timezone=timezone(TIMEZONE)
)


def check_and_publish_news(bot):

    try:
        logger.info("Starting automatic news check.")

        news_items = fetch_all_news()
        filtered_items = filter_news(news_items)

        if not filtered_items:
            logger.info("No new relevant news found.")
            return

        from utils.publisher import publish_news

        for item in filtered_items:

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
                    "Published news: %s",
                    item["title"]
                )

            else:

                logger.error(
                    "News publishing failed: %s",
                    result.get("error")
                )

    except Exception:

        logger.exception("Automatic news check failed.")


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

        logger.exception("Automatic backup failed.")


def start_scheduler(bot):

    if scheduler.running:
        return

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
        datetime.now(timezone(TIMEZONE))
    )

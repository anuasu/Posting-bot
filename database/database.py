# ==========================================
# BITTRADO NEWS BOT
# DATABASE MANAGEMENT SYSTEM
# ==========================================

import sqlite3
from datetime import datetime
import pytz

from configuration import DATABASE_FILE, TIMEZONE


# ---------- TIME SETTINGS ----------

def get_current_time():
    timezone = pytz.timezone(TIMEZONE)
    return datetime.now(timezone).strftime("%Y-%m-%d %H:%M:%S")


# ---------- DATABASE CONNECTION ----------

def get_connection():
    connection = sqlite3.connect(
        DATABASE_FILE,
        timeout=30
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")

    return connection


# ---------- INITIALIZE DATABASE ----------

def init_database():

    connection = get_connection()
    cursor = connection.cursor()

    # USERS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            joined_at TEXT,
            last_active TEXT,
            is_blocked INTEGER DEFAULT 0
        )
    """)

    # POSTS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT,
            description TEXT,
            source_name TEXT,
            source_url TEXT,
            image_url TEXT,
            telegram_message_id INTEGER,
            channel_id TEXT,
            language TEXT,
            published_at TEXT,
            status TEXT DEFAULT 'published'
        )
    """)

    # NEWS CACHE TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS news_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            news_hash TEXT UNIQUE,
            title TEXT,
            source_url TEXT,
            first_seen TEXT
        )
    """)

    # DAILY STATISTICS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            stat_date TEXT UNIQUE,
            total_posts INTEGER DEFAULT 0,
            crypto_posts INTEGER DEFAULT 0,
            gold_posts INTEGER DEFAULT 0,
            stock_posts INTEGER DEFAULT 0,
            global_posts INTEGER DEFAULT 0
        )
    """)

    # BROADCAST HISTORY TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS broadcasts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id INTEGER,
            message_type TEXT,
            message_text TEXT,
            total_users INTEGER DEFAULT 0,
            successful INTEGER DEFAULT 0,
            failed INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)

    # BACKUP HISTORY TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS backups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            backup_file TEXT,
            backup_type TEXT,
            backup_size INTEGER DEFAULT 0,
            status TEXT,
            created_at TEXT
        )
    """)

    # ADMINS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            admin_id INTEGER PRIMARY KEY,
            role TEXT DEFAULT 'admin',
            added_at TEXT
        )
    """)

    # BOT SETTINGS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bot_settings (
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT,
            updated_at TEXT
        )
    """)

    # ERROR LOGS TABLE
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS error_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            error_type TEXT,
            error_message TEXT,
            created_at TEXT
        )
    """)

    # INDEXES
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_posts_date
        ON posts(published_at)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_posts_category
        ON posts(category)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_users_active
        ON users(last_active)
    """)

    connection.commit()
    connection.close()


# ---------- SAVE USER ----------

def save_user(user_id, username=None, first_name=None):

    connection = get_connection()
    cursor = connection.cursor()

    current_time = get_current_time()

    cursor.execute("""
        INSERT INTO users (
            user_id,
            username,
            first_name,
            joined_at,
            last_active
        )
        VALUES (?, ?, ?, ?, ?)

        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            first_name = excluded.first_name,
            last_active = excluded.last_active
    """, (
        user_id,
        username,
        first_name,
        current_time,
        current_time
    ))

    connection.commit()
    connection.close()


# ---------- GET USER ----------

def get_user(user_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM users
        WHERE user_id = ?
    """, (user_id,))

    result = cursor.fetchone()
    connection.close()

    return dict(result) if result else None


# ---------- GET ALL USERS ----------

def get_all_users():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM users
        ORDER BY joined_at DESC
    """)

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return results


# ---------- GET TOTAL USERS ----------

def get_total_users():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*) FROM users
    """)

    result = cursor.fetchone()[0]
    connection.close()

    return result


# ---------- GET ACTIVE USERS ----------

def get_active_users():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*) FROM users
        WHERE is_blocked = 0
    """)

    result = cursor.fetchone()[0]
    connection.close()

    return result


# ---------- SAVE POST ----------

def save_post(
    title,
    category=None,
    description=None,
    source_name=None,
    source_url=None,
    image_url=None,
    telegram_message_id=None,
    channel_id=None,
    language=None,
    status="published"
):

    connection = get_connection()
    cursor = connection.cursor()

    published_at = get_current_time()

    cursor.execute("""
        INSERT INTO posts (
            title,
            category,
            description,
            source_name,
            source_url,
            image_url,
            telegram_message_id,
            channel_id,
            language,
            published_at,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title,
        category,
        description,
        source_name,
        source_url,
        image_url,
        telegram_message_id,
        channel_id,
        language,
        published_at,
        status
    ))

    post_id = cursor.lastrowid

    connection.commit()
    connection.close()

    return post_id


# ---------- GET POST ----------

def get_post(post_id):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM posts
        WHERE id = ?
    """, (post_id,))

    result = cursor.fetchone()
    connection.close()

    return dict(result) if result else None


# ---------- GET TODAY POSTS ----------

def get_today_posts():

    connection = get_connection()

    today = get_current_time()[:10]

    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM posts
        WHERE DATE(published_at) = ?
        AND status = 'published'
        ORDER BY published_at DESC
    """, (today,))

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return results


# ---------- GET TOTAL POSTS ----------

def get_total_posts():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT COUNT(*) FROM posts
        WHERE status = 'published'
    """)

    result = cursor.fetchone()[0]
    connection.close()

    return result


# ---------- GET POSTS BY DATE ----------

def get_posts_by_date(date):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM posts
        WHERE DATE(published_at) = ?
        ORDER BY published_at DESC
    """, (date,))

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return results


# ---------- CHECK DUPLICATE NEWS ----------

def is_news_duplicate(news_hash):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id FROM news_cache
        WHERE news_hash = ?
    """, (news_hash,))

    result = cursor.fetchone()
    connection.close()

    return result is not None


# ---------- SAVE NEWS CACHE ----------

def save_news_cache(news_hash, title, source_url=None):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO news_cache (
                news_hash,
                title,
                source_url,
                first_seen
            )
            VALUES (?, ?, ?, ?)
        """, (
            news_hash,
            title,
            source_url,
            get_current_time()
        ))

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


# ---------- SAVE ERROR LOG ----------

def save_error(error_type, error_message):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO error_logs (
            error_type,
            error_message,
            created_at
        )
        VALUES (?, ?, ?)
    """, (
        error_type,
        str(error_message),
        get_current_time()
    ))

    connection.commit()
    connection.close()


# ---------- GET ERROR LOGS ----------

def get_error_logs(limit=50):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT * FROM error_logs
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return results


# ==========================================
# DATABASE FILE INITIALIZED
# ==========================================

# ==========================================
# BITTRADO NEWS BOT
# MAIN CONFIGURATION
# ==========================================

# ---------- BOT SETTINGS ----------

BOT_TOKEN = "9273453420:AAEnWdyuic5abAKHSj80LWvmsupGnRqkQ3s"

BOT_NAME = "BITTRADO"

BOT_ENABLED = True


# ---------- CHANNEL SETTINGS ----------

CHANNEL_ID = "@TradeTheCoin"

CHANNEL_USERNAME = "@TradeTheCoin"


# ---------- ADMIN SETTINGS ----------

ADMIN_IDS = [
    8731225978,
    7331380618,
]


# ---------- DATABASE SETTINGS ----------

DATABASE_FILE = "bittrado.db"


# ---------- TIME SETTINGS ----------

TIMEZONE = "Asia/Kolkata"


# ---------- NEWS SETTINGS ----------

NEWS_CHECK_INTERVAL = 1

MIN_POST_INTERVAL = 5

MAX_POSTS_PER_DAY = 100


# ---------- NEWS CATEGORIES ----------

NEWS_CATEGORIES = [
    "Bitcoin",
    "Ethereum",
    "Solana",
    "Altcoins",
    "Indian Crypto News",
    "Gold & Silver",
    "Stock Market",
    "Global Financial News",
    "Trading & Market Updates",
]


# ---------- LANGUAGE SETTINGS ----------

DEFAULT_LANGUAGE = "English"

INDIAN_NEWS_LANGUAGE = "Hinglish"

INTERNATIONAL_NEWS_LANGUAGE = "English"


# ---------- BACKUP SETTINGS ----------

BACKUP_ENABLED = True

AUTOMATIC_BACKUP_TIME = "00:00"

BACKUP_RETENTION_DAYS = 30

BACKUP_DIRECTORY = "backups"


# ---------- USER SETTINGS ----------

SAVE_USER_DATA = True

TRACK_USER_ACTIVITY = True


# ---------- BROADCAST SETTINGS ----------

BROADCAST_ENABLED = True


# ---------- IMAGE SETTINGS ----------

ATTACH_NEWS_IMAGES = True

GENERATE_MARKET_GRAPHICS = True


# ---------- DUPLICATE NEWS SETTINGS ----------

DUPLICATE_FILTER_ENABLED = True


# ---------- LOGGING SETTINGS ----------

LOGGING_ENABLED = True

LOG_FILE = "bittrado.log"


# ==========================================
# CONFIGURATION READY
# ==========================================

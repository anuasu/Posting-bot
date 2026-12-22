# ==========================================
# BITTRADO NEWS BOT
# BACKUP & RECOVERY MANAGER
# ==========================================

import os
import sqlite3
import shutil

from datetime import datetime, timedelta

import pytz

from configuration import (
    DATABASE_FILE,
    BACKUP_DIRECTORY,
    BACKUP_RETENTION_DAYS,
    TIMEZONE
)

from database.database import get_connection


# ---------- TIME ----------

def get_current_time():
    timezone = pytz.timezone(TIMEZONE)
    return datetime.now(timezone)


# ---------- CREATE BACKUP FOLDER ----------

def create_backup_folder():
    os.makedirs(BACKUP_DIRECTORY, exist_ok=True)


# ---------- SAVE BACKUP HISTORY ----------

def save_backup_history(
    filename,
    backup_type,
    backup_size,
    status
):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO backups (
            backup_file,
            backup_type,
            backup_size,
            status,
            created_at
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        filename,
        backup_type,
        backup_size,
        status,
        get_current_time().strftime("%Y-%m-%d %H:%M:%S")
    ))

    connection.commit()
    connection.close()


# ---------- CREATE BACKUP ----------

def create_backup(backup_type="manual"):

    create_backup_folder()

    timestamp = get_current_time().strftime(
        "%Y%m%d_%H%M%S"
    )

    filename = f"bittrado_{backup_type}_{timestamp}.db"

    backup_path = os.path.join(
        BACKUP_DIRECTORY,
        filename
    )

    source = None
    destination = None

    try:
        source = sqlite3.connect(DATABASE_FILE)
        destination = sqlite3.connect(backup_path)

        source.backup(destination)

        destination.close()
        source.close()

        destination = None
        source = None

        # Verify backup
        check_connection = sqlite3.connect(
            backup_path
        )

        result = check_connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        check_connection.close()

        if result != "ok":
            raise Exception("Backup integrity check failed")

        backup_size = os.path.getsize(backup_path)

        save_backup_history(
            filename,
            backup_type,
            backup_size,
            "success"
        )

        cleanup_old_backups()

        return {
            "success": True,
            "filename": filename,
            "path": backup_path,
            "size": backup_size
        }

    except Exception as error:

        if destination:
            destination.close()

        if source:
            source.close()

        if os.path.exists(backup_path):
            os.remove(backup_path)

        save_backup_history(
            filename,
            backup_type,
            0,
            "failed"
        )

        return {
            "success": False,
            "error": str(error)
        }


# ---------- LIST AVAILABLE BACKUPS ----------

def get_available_backups():

    create_backup_folder()

    backups = []

    for filename in os.listdir(BACKUP_DIRECTORY):

        if not filename.endswith(".db"):
            continue

        path = os.path.join(
            BACKUP_DIRECTORY,
            filename
        )

        if not os.path.isfile(path):
            continue

        backups.append({
            "filename": filename,
            "path": path,
            "size": os.path.getsize(path),
            "created": datetime.fromtimestamp(
                os.path.getmtime(path),
                pytz.timezone(TIMEZONE)
            ).strftime("%Y-%m-%d %H:%M:%S")
        })

    backups.sort(
        key=lambda item: item["created"],
        reverse=True
    )

    return backups


# ---------- CLEAN OLD BACKUPS ----------

def cleanup_old_backups():

    create_backup_folder()

    cutoff = get_current_time() - timedelta(
        days=BACKUP_RETENTION_DAYS
    )

    for filename in os.listdir(BACKUP_DIRECTORY):

        if not filename.endswith(".db"):
            continue

        path = os.path.join(
            BACKUP_DIRECTORY,
            filename
        )

        modified_time = datetime.fromtimestamp(
            os.path.getmtime(path),
            pytz.timezone(TIMEZONE)
        )

        if modified_time < cutoff:
            os.remove(path)

    connection = get_connection()
    cursor = connection.cursor()

    cutoff_text = cutoff.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    cursor.execute("""
        DELETE FROM backups
        WHERE created_at < ?
    """, (cutoff_text,))

    connection.commit()
    connection.close()


# ---------- VALIDATE BACKUP ----------

def validate_backup(backup_path):

    if not os.path.isfile(backup_path):
        return False

    try:
        connection = sqlite3.connect(
            backup_path
        )

        result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        connection.close()

        return result == "ok"

    except Exception:
        return False


# ---------- RESTORE DATABASE ----------

def restore_backup(backup_path):

    if not validate_backup(backup_path):
        return {
            "success": False,
            "error": "Invalid or corrupted backup file."
        }

    safety_backup = create_backup(
        backup_type="before_recovery"
    )

    if not safety_backup["success"]:
        return {
            "success": False,
            "error": "Could not create safety backup."
        }

    source = None
    destination = None

    try:
        source = sqlite3.connect(
            backup_path
        )

        destination = sqlite3.connect(
            DATABASE_FILE,
            timeout=30
        )

        source.backup(destination)

        destination.close()
        source.close()

        return {
            "success": True,
            "message": "Database restored successfully.",
            "safety_backup": safety_backup["filename"]
        }

    except Exception as error:

        if source:
            source.close()

        if destination:
            destination.close()

        return {
            "success": False,
            "error": str(error)
        }


# ==========================================
# BACKUP MANAGER READY
# ==========================================

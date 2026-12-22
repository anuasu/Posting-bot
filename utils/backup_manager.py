# ==========================================
# BITTRADO - BACKUP & RECOVERY MANAGER
# ==========================================

import os
import sqlite3
import tempfile
from datetime import datetime, timedelta

import pytz

from configuration import (
    DATABASE_FILE,
    BACKUP_DIRECTORY,
    BACKUP_RETENTION_DAYS,
    TIMEZONE,
)
from database.database import get_connection

REQUIRED_TABLE_COLUMNS = {
    "users": {"user_id", "username", "first_name", "joined_at", "last_active", "is_blocked"},
    "posts": {"id", "title", "category", "source_url", "published_at", "status"},
    "news_cache": {"id", "news_hash", "title", "source_url", "first_seen"},
    "backups": {"id", "backup_file", "backup_type", "backup_size", "status", "created_at"},
}


def get_current_time():
    return datetime.now(pytz.timezone(TIMEZONE))


def create_backup_folder():
    os.makedirs(BACKUP_DIRECTORY, exist_ok=True)


def _safe_close(connection):
    if connection is not None:
        try:
            connection.close()
        except Exception:
            pass


def save_backup_history(filename, backup_type, backup_size, status):
    connection = None
    try:
        connection = get_connection()
        connection.execute(
            """INSERT INTO backups
               (backup_file, backup_type, backup_size, status, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                filename,
                backup_type,
                int(backup_size or 0),
                status,
                get_current_time().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        connection.commit()
        return True
    finally:
        _safe_close(connection)


def _check_sqlite_integrity(path):
    connection = None
    try:
        connection = sqlite3.connect(f"file:{os.path.abspath(path)}?mode=ro", uri=True, timeout=20)
        result = connection.execute("PRAGMA integrity_check").fetchone()
        return bool(result and result[0] == "ok")
    except Exception:
        return False
    finally:
        _safe_close(connection)


def validate_backup(backup_path):
    """Check SQLite integrity and ensure this is a BITTRADO database."""
    if not backup_path or not os.path.isfile(backup_path):
        return False
    if not _check_sqlite_integrity(backup_path):
        return False

    connection = None
    try:
        connection = sqlite3.connect(f"file:{os.path.abspath(backup_path)}?mode=ro", uri=True, timeout=20)
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        for table, required_columns in REQUIRED_TABLE_COLUMNS.items():
            if table not in tables:
                return False
            columns = {
                row[1] for row in connection.execute(f'PRAGMA table_info("{table}")').fetchall()
            }
            if not required_columns.issubset(columns):
                return False
        return True
    except Exception:
        return False
    finally:
        _safe_close(connection)


def create_backup(backup_type="manual"):
    create_backup_folder()
    timestamp = get_current_time().strftime("%Y%m%d_%H%M%S_%f")
    safe_type = "".join(ch for ch in str(backup_type) if ch.isalnum() or ch in "_-" )[:30] or "manual"
    filename = f"bittrado_{safe_type}_{timestamp}.db"
    backup_path = os.path.join(BACKUP_DIRECTORY, filename)
    source = destination = None

    try:
        if not os.path.isfile(DATABASE_FILE):
            raise FileNotFoundError(f"Database not found: {DATABASE_FILE}")
        source = sqlite3.connect(DATABASE_FILE, timeout=30)
        destination = sqlite3.connect(backup_path, timeout=30)
        source.backup(destination)
        destination.commit()
        _safe_close(destination)
        destination = None
        _safe_close(source)
        source = None

        if not validate_backup(backup_path):
            raise RuntimeError("Backup failed SQLite integrity or BITTRADO schema validation.")

        size = os.path.getsize(backup_path)
        history_saved = True
        history_error = None
        try:
            save_backup_history(filename, safe_type, size, "success")
        except Exception as exc:
            # The valid backup is kept even if history logging fails.
            history_saved = False
            history_error = str(exc)

        try:
            cleanup_old_backups()
        except Exception:
            pass

        result = {
            "success": True,
            "filename": filename,
            "path": backup_path,
            "size": size,
            "history_saved": history_saved,
        }
        if history_error:
            result["warning"] = f"Backup created, but history could not be saved: {history_error}"
        return result

    except Exception as exc:
        _safe_close(destination)
        _safe_close(source)
        if os.path.exists(backup_path):
            try:
                os.remove(backup_path)
            except OSError:
                pass
        try:
            save_backup_history(filename, safe_type, 0, "failed")
        except Exception:
            pass
        return {"success": False, "error": str(exc)}


def get_available_backups():
    create_backup_folder()
    backups = []
    for filename in os.listdir(BACKUP_DIRECTORY):
        if not filename.lower().endswith(".db"):
            continue
        path = os.path.join(BACKUP_DIRECTORY, filename)
        if not os.path.isfile(path):
            continue
        stat = os.stat(path)
        created = datetime.fromtimestamp(stat.st_mtime, pytz.timezone(TIMEZONE))
        backups.append({
            "filename": filename,
            "path": path,
            "size": stat.st_size,
            "created": created.strftime("%Y-%m-%d %H:%M:%S"),
            "valid": validate_backup(path),
        })
    return sorted(backups, key=lambda item: item["created"], reverse=True)


def cleanup_old_backups():
    create_backup_folder()
    cutoff = get_current_time() - timedelta(days=max(1, int(BACKUP_RETENTION_DAYS)))
    removed = 0
    for filename in os.listdir(BACKUP_DIRECTORY):
        if not filename.lower().endswith(".db"):
            continue
        path = os.path.join(BACKUP_DIRECTORY, filename)
        if os.path.isfile(path):
            modified = datetime.fromtimestamp(os.path.getmtime(path), pytz.timezone(TIMEZONE))
            if modified < cutoff:
                os.remove(path)
                removed += 1

    connection = None
    try:
        connection = get_connection()
        connection.execute(
            "DELETE FROM backups WHERE created_at < ?",
            (cutoff.strftime("%Y-%m-%d %H:%M:%S"),),
        )
        connection.commit()
    finally:
        _safe_close(connection)
    return removed


def restore_backup(backup_path):
    """Restore a validated BITTRADO DB using a same-directory atomic swap."""
    if not validate_backup(backup_path):
        return {"success": False, "error": "Invalid, corrupted, or incompatible BITTRADO backup."}

    safety = create_backup("before_recovery")
    if not safety.get("success"):
        return {"success": False, "error": "Could not create a safety backup; recovery was cancelled."}

    database_dir = os.path.dirname(os.path.abspath(DATABASE_FILE)) or "."
    os.makedirs(database_dir, exist_ok=True)
    temp_path = None
    source = destination = None
    try:
        fd, temp_path = tempfile.mkstemp(prefix="bittrado_restore_", suffix=".db", dir=database_dir)
        os.close(fd)
        source = sqlite3.connect(backup_path, timeout=30)
        destination = sqlite3.connect(temp_path, timeout=30)
        source.backup(destination)
        destination.commit()
        _safe_close(destination)
        destination = None
        _safe_close(source)
        source = None

        if not validate_backup(temp_path):
            raise RuntimeError("Temporary restored database failed validation.")

        # Ensure SQLite has no open handles before replacing the live file.
        for suffix in ("-wal", "-shm"):
            sidecar = os.path.abspath(DATABASE_FILE) + suffix
            if os.path.exists(sidecar):
                os.remove(sidecar)
        os.replace(temp_path, DATABASE_FILE)
        temp_path = None
        return {
            "success": True,
            "message": "Database restored successfully.",
            "safety_backup": safety["filename"],
        }
    except Exception as exc:
        return {"success": False, "error": str(exc), "safety_backup": safety.get("filename")}
    finally:
        _safe_close(source)
        _safe_close(destination)
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


# Backward-compatible alias used by older modules.
validate_database_backup = validate_backup

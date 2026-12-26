
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from core.config import settings

STORAGE_DIR = settings.storage_dir
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
DATABASE_PATH = settings.conversations_db

STORAGE_DIR.mkdir(parents=True, exist_ok=True)


class UserDatabase:

    def __init__(self, database_path=DATABASE_PATH):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize_database()

    @contextmanager
    def get_connection(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            yield connection
            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def initialize_database(self):
        with self.get_connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_users_email
                ON users(email)
            """)

    def create_user(self, email, password_hash):
        user_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).isoformat()

        with self.get_connection() as connection:
            connection.execute("""
                INSERT INTO users (
                    user_id,
                    email,
                    password_hash,
                    is_active,
                    created_at
                )
                VALUES (?, ?, ?, 1, ?)
            """, (
                user_id,
                email,
                password_hash,
                created_at
            ))

        return self.get_user_by_id(user_id)

    def get_user_by_email(self, email):
        with self.get_connection() as connection:
            row = connection.execute("""
                SELECT *
                FROM users
                WHERE email = ?
            """, (email,)).fetchone()

        return dict(row) if row else None

    def get_user_by_id(self, user_id):
        with self.get_connection() as connection:
            row = connection.execute("""
                SELECT *
                FROM users
                WHERE user_id = ?
            """, (user_id,)).fetchone()

        return dict(row) if row else None


user_database = UserDatabase()

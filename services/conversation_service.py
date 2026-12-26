
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

# ------------------------------------------
# CONVERSATION MEMORY SERVICE
# ------------------------------------------
# Keep the database inside the existing storage directory
from core.config import settings

STORAGE_DIR = settings.storage_dir
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# Use the existing database so previous conversations are preserved
DATABASE_PATH = settings.conversations_db

# Maximum lengths for automatically generated and manually entered titles
AUTO_TITLE_MAX_LENGTH = 60
MANUAL_TITLE_MAX_LENGTH = 100


class ConversationManager:

    def __init__(self, database_path=DATABASE_PATH):
     self.database_path = Path(database_path)
     self.database_path.parent.mkdir(parents=True, exist_ok=True)
     self.initialize_database()

    def get_current_time(self):
        # Store timestamps consistently in UTC
        return datetime.now(timezone.utc).isoformat()

    @contextmanager
    def get_connection(self):
        # Open a new SQLite connection for this operation
        connection = sqlite3.connect(self.database_path)

        # Allow database rows to be accessed using column names
        connection.row_factory = sqlite3.Row

        # Enable foreign-key constraints for this connection
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            # Make the connection available to the calling method
            yield connection

            # Save changes if the operation completed successfully
            connection.commit()

        except Exception:
            # Roll back incomplete changes if an error occurs
            connection.rollback()
            raise

        finally:
            # Always close the connection to release resources
            connection.close()

    def initialize_database(self):
        # Create the required tables without deleting existing data
        with self.get_connection() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            # Check whether an older database already has a title column
            columns = connection.execute(
                "PRAGMA table_info(conversations)"
            ).fetchall()

            column_names = [column["name"] for column in columns]

            # Add the title column only when it is missing
            if "title" not in column_names:
                connection.execute("""
                    ALTER TABLE conversations
                    ADD COLUMN title TEXT
                """)

            # Store individual messages linked to their conversations
            connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(conversation_id)
                        ON DELETE CASCADE
                )
            """)

            # Improve the speed of conversation history retrieval
            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_messages_conversation
                ON messages(conversation_id, id)
            """)

    def generate_title(self, message):
        # Replace multiple spaces and line breaks with single spaces
        title = " ".join(message.split())

        # Do not generate a title from an empty message
        if not title:
            return None

        # Keep short titles unchanged
        if len(title) <= AUTO_TITLE_MAX_LENGTH:
            return title

        # Shorten long titles without unnecessarily cutting a word
        shortened = title[:AUTO_TITLE_MAX_LENGTH - 3]
        last_space = shortened.rfind(" ")

        # Prefer a word boundary when it does not make the title too short
        if last_space >= 35:
            shortened = shortened[:last_space]

        return shortened.rstrip(" ,.!?;:-") + "..."

    def create_conversation(self, conversation_id):
        # Reject missing conversation identifiers
        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise ValueError("Conversation ID cannot be empty.")

        current_time = self.get_current_time()

        # Create the conversation only if it does not already exist
        with self.get_connection() as connection:
            connection.execute("""
                INSERT OR IGNORE INTO conversations
                (conversation_id, created_at, updated_at)
                VALUES (?, ?, ?)
            """, (conversation_id, current_time, current_time))

        return conversation_id

    def add_message(self, conversation_id, role, content):
        # Validate the information before saving the message
        if not isinstance(conversation_id, str) or not conversation_id.strip():
            raise ValueError("Conversation ID cannot be empty.")

        if not isinstance(role, str) or not role.strip():
            raise ValueError("Message role cannot be empty.")

        if not isinstance(content, str):
            raise TypeError("Message content must be a string.")

        current_time = self.get_current_time()

        # Generate a title only from a meaningful user message
        automatic_title = None

        if role == "user" and content.strip():
            automatic_title = self.generate_title(content)

        # Create the conversation and save the message atomically
        with self.get_connection() as connection:

            # Create the conversation if this is its first message
            connection.execute("""
                INSERT OR IGNORE INTO conversations
                (conversation_id, created_at, updated_at)
                VALUES (?, ?, ?)
            """, (conversation_id, current_time, current_time))

            # Save the message in its original form
            connection.execute("""
                INSERT INTO messages
                (conversation_id, role, content, created_at)
                VALUES (?, ?, ?, ?)
            """, (conversation_id, role, content, current_time))

            # Set the automatic title only when no title exists.
            # This protects titles that the user has manually renamed.
            connection.execute("""
                UPDATE conversations
                SET
                    updated_at = ?,
                    title = COALESCE(NULLIF(TRIM(title), ''), ?)
                WHERE conversation_id = ?
            """, (current_time, automatic_title, conversation_id))

    def rename_conversation(self, conversation_id, new_title):
        # Validate the manually entered title
        if not isinstance(new_title, str):
            raise TypeError("Conversation title must be a string.")

        # Normalize unnecessary spaces and line breaks
        new_title = " ".join(new_title.split())

        if not new_title:
            raise ValueError("Conversation title cannot be empty.")

        # Prevent excessively long titles
        if len(new_title) > MANUAL_TITLE_MAX_LENGTH:
            raise ValueError(
                f"Conversation title cannot exceed "
                f"{MANUAL_TITLE_MAX_LENGTH} characters."
            )

        current_time = self.get_current_time()

        # Update the title and last activity timestamp
        with self.get_connection() as connection:

            cursor = connection.execute("""
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE conversation_id = ?
            """, (new_title, current_time, conversation_id))

            # Return False if the conversation does not exist
            return cursor.rowcount > 0

    def get_history(self, conversation_id):
        # Retrieve messages in the order they were originally saved
        with self.get_connection() as connection:

            rows = connection.execute("""
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,)).fetchall()

        # Return the structure expected by the orchestrator
        return [
            {
                "role": row["role"],
                "content": row["content"]
            }
            for row in rows
        ]

    def list_conversations(self, limit=20):
        # Validate and restrict the requested number of conversations
        limit = int(limit)
        limit = max(1, min(limit, 100))

        # Retrieve recent conversations with their message counts
        with self.get_connection() as connection:

            rows = connection.execute("""
                SELECT
                    c.conversation_id,
                    c.title,
                    c.created_at,
                    c.updated_at,
                    COUNT(m.id) AS message_count
                FROM conversations AS c
                LEFT JOIN messages AS m
                    ON c.conversation_id = m.conversation_id
                GROUP BY c.conversation_id
                ORDER BY c.updated_at DESC
                LIMIT ?
            """, (limit,)).fetchall()

        # Convert database rows into ordinary Python dictionaries
        return [
            {
                "conversation_id": row["conversation_id"],
                "title": row["title"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "message_count": row["message_count"]
            }
            for row in rows
        ]

    def get_conversation(self, conversation_id):
        # Retrieve the conversation metadata
        with self.get_connection() as connection:

            row = connection.execute("""
                SELECT conversation_id, title, created_at, updated_at
                FROM conversations
                WHERE conversation_id = ?
            """, (conversation_id,)).fetchone()

        # Return None if the conversation does not exist
        if row is None:
            return None

        # Retrieve the complete message history
        messages = self.get_history(conversation_id)

        # Return conversation details and messages together
        return {
            "conversation_id": row["conversation_id"],
            "title": row["title"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "messages": messages
        }

    def clear_conversation(self, conversation_id):
        # Delete the conversation and its messages.
        # ON DELETE CASCADE handles the associated message deletion.
        with self.get_connection() as connection:

            cursor = connection.execute("""
                DELETE FROM conversations
                WHERE conversation_id = ?
            """, (conversation_id,))

            # Tell the caller whether a conversation was actually deleted
            return cursor.rowcount > 0


# Create one shared conversation manager for the application
conversation_manager = ConversationManager()

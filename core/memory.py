import sqlite3
from datetime import datetime, timezone
from .config import DB_PATH


class MemoryStore:
    def __init__(self, db_path=DB_PATH):
        self.db_path = str(db_path)
        self.initialize()

    def connect(self):
        return sqlite3.connect(self.db_path)

    def initialize(self):
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    remind_at TEXT,
                    completed INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
            """)

    def save_message(self, role, content):
        with self.connect() as db:
            db.execute(
                "INSERT INTO conversations(role, content, created_at) VALUES (?, ?, ?)",
                (role, content, datetime.now(timezone.utc).isoformat()),
            )

    def add_memory(self, content):
        with self.connect() as db:
            cursor = db.execute(
                "INSERT INTO memories(content, created_at) VALUES (?, ?)",
                (content, datetime.now(timezone.utc).isoformat()),
            )
            return cursor.lastrowid

    def list_memories(self):
        with self.connect() as db:
            return db.execute(
                "SELECT id, content, created_at FROM memories ORDER BY id DESC"
            ).fetchall()

    def delete_memory(self, memory_id):
        with self.connect() as db:
            db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))

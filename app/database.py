"""
SQLite database initialisation and connection helpers.
Using SQLite so reviewers need zero external services to run this.
"""

import sqlite3
import os
from pathlib import Path

DB_PATH = os.getenv("DB_PATH", "insights.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            created_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS events (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         TEXT NOT NULL,
            event_type      TEXT NOT NULL,          -- 'read_start' | 'read_end' | 'browse'
            category        TEXT,                   -- 'tech' | 'news' | 'science' etc.
            title           TEXT,
            url             TEXT,
            duration_sec    INTEGER,                -- for read_end events
            completed       INTEGER DEFAULT 0,      -- 1 = read to end
            occurred_at     TEXT NOT NULL,          -- ISO-8601 UTC
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE INDEX IF NOT EXISTS idx_events_user  ON events(user_id);
        CREATE INDEX IF NOT EXISTS idx_events_time  ON events(occurred_at);

        CREATE TABLE IF NOT EXISTS insight_cache (
            user_id     TEXT PRIMARY KEY,
            payload     TEXT NOT NULL,              -- JSON
            generated_at TEXT DEFAULT (datetime('now'))
        );
    """)
    conn.commit()
    conn.close()

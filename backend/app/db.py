"""SQLite storage for users, sessions, preferences, watchlists and daily predictions."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    display_name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);

CREATE TABLE IF NOT EXISTS user_settings (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    preferences TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS watchlist (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    ticker TEXT NOT NULL,
    added_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_id, ticker)
);

CREATE TABLE IF NOT EXISTS daily_predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    model TEXT NOT NULL,
    last_close REAL NOT NULL,
    pred_1d REAL NOT NULL,
    pred_5d REAL NOT NULL,
    lower_5d REAL NOT NULL,
    upper_5d REAL NOT NULL,
    expected_return_1d REAL NOT NULL,
    expected_return_5d REAL NOT NULL,
    signal TEXT NOT NULL,
    backtest_dir_accuracy REAL NOT NULL,
    beats_baseline INTEGER NOT NULL,
    actual_1d REAL,
    actual_5d REAL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (ticker, as_of_date, model)
);
CREATE INDEX IF NOT EXISTS idx_predictions_date ON daily_predictions(as_of_date);

-- News: one row per ticker per UTC day, stored only once that day has ended.
-- articles = how many matching articles the source saw; tone = their average
-- sentiment (NULL when there were none). A missing row means "not fetched".
CREATE TABLE IF NOT EXISTS news_daily (
    ticker TEXT NOT NULL,
    day TEXT NOT NULL,
    source TEXT NOT NULL,
    articles INTEGER NOT NULL,
    tone REAL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (ticker, day, source)
);

-- Every fetch attempt, so failures are visible and gaps can be explained.
CREATE TABLE IF NOT EXISTS news_fetch_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    source TEXT NOT NULL,
    start_day TEXT NOT NULL,
    end_day TEXT NOT NULL,
    status TEXT NOT NULL,
    message TEXT,
    fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def _db_path() -> Path:
    path = Path(get_settings().database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    """Open a connection, commit on success, roll back on error, always close."""
    conn = sqlite3.connect(_db_path(), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)
        # Columns added after the first release; ALTER TABLE keeps existing rows.
        have = {r["name"] for r in conn.execute("PRAGMA table_info(daily_predictions)")}
        for column in ("prob_up_1d", "prob_up_5d"):
            if column not in have:
                conn.execute(f"ALTER TABLE daily_predictions ADD COLUMN {column} REAL")

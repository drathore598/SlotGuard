import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE CHECK(length(trim(name)) > 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resource_id INTEGER NOT NULL REFERENCES resources(id),
    user_id TEXT NOT NULL CHECK(length(trim(user_id)) > 0),
    start_ts INTEGER NOT NULL,
    end_ts INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'CONFIRMED'
        CHECK (status IN ('CONFIRMED', 'CANCELLED')),
    created_at INTEGER NOT NULL, CHECK (end_ts > start_ts)
);

CREATE INDEX IF NOT EXISTS idx_bookings_confirmed_window
ON bookings(resource_id, start_ts, end_ts)
WHERE status = 'CONFIRMED';

CREATE TRIGGER IF NOT EXISTS trg_bookings_no_overlap_insert
BEFORE INSERT ON bookings
WHEN NEW.status = 'CONFIRMED'
BEGIN
    SELECT RAISE(ABORT, 'SLOT_CONFLICT')
    WHERE EXISTS (
        SELECT 1 FROM bookings
        WHERE resource_id = NEW.resource_id
            AND status = 'CONFIRMED'
            AND start_ts < NEW.end_ts
            AND end_ts > NEW.start_ts
    );
END;

CREATE TRIGGER IF NOT EXISTS trg_bookings_no_overlap_update
BEFORE UPDATE OF resource_id, start_ts, end_ts, status ON bookings
WHEN NEW.status = 'CONFIRMED'
BEGIN
    SELECT RAISE(ABORT, 'SLOT_CONFLICT')
    WHERE EXISTS(
        SELECT 1 FROM bookings
        WHERE resource_id = NEW.resource_id
            AND status = 'CONFIRMED'
            AND id != NEW.id
            AND start_ts < NEW.end_ts
            AND end_ts > NEW.start_ts
    );
END;
"""


def get_connection(
    db_path: str | Path,
    *,
    check_same_thread: bool = True,
) -> sqlite3.Connection:
    """Open a SQLite connection configured for explicit transactions."""
    conn = sqlite3.connect(
        db_path, timeout=5.0, isolation_level=None, check_same_thread=check_same_thread
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create SlotGuard tables, partial index, and conflict triggers."""
    conn.executescript(SCHEMA_SQL)


@contextmanager
def transaction(conn: sqlite3.Connection) -> Generator[sqlite3.Connection]:
    """Run operations inside an immediate write transaction."""
    conn.execute("BEGIN IMMEDIATE;")
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise

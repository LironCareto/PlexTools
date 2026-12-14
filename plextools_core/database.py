"""Read-only SQLite access for Plex databases."""
import sqlite3
from pathlib import Path


def open_readonly(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite database with two independent read-only safeguards."""
    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")

    uri = db_path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn

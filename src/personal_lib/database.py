import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]

DDL = """
CREATE TABLE IF NOT EXISTS titles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    subtitle TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL,
    year INTEGER,
    creators TEXT NOT NULL DEFAULT '[]',
    tags TEXT NOT NULL DEFAULT '[]',
    summary TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL DEFAULT 'planned',
    wishlist INTEGER NOT NULL DEFAULT 0,
    favorite INTEGER NOT NULL DEFAULT 0,
    rating INTEGER NOT NULL DEFAULT 0,
    palette TEXT NOT NULL DEFAULT 'amber',
    details TEXT NOT NULL DEFAULT '{}',
    revision INTEGER NOT NULL DEFAULT 1,
    added_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    changed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS copies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title_id INTEGER NOT NULL REFERENCES titles(id) ON DELETE CASCADE,
    format TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    condition TEXT NOT NULL DEFAULT 'Good',
    acquired_on TEXT,
    reference TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS collections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT 'amber'
);
CREATE TABLE IF NOT EXISTS collection_titles (
    collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    title_id INTEGER NOT NULL REFERENCES titles(id) ON DELETE CASCADE,
    position INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY(collection_id,title_id)
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title_id INTEGER REFERENCES titles(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    action TEXT NOT NULL,
    description TEXT NOT NULL,
    recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS preferences (
    name TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS title_kind ON titles(kind, title);
CREATE INDEX IF NOT EXISTS title_state ON titles(state, favorite);
CREATE INDEX IF NOT EXISTS copy_title ON copies(title_id);
CREATE INDEX IF NOT EXISTS collection_order ON collection_titles(collection_id,position);
"""


def default_path():
    return (
        Path(os.environ.get("PERSONAL_LIB_DB", PROJECT / "data" / "library.sqlite3"))
        .expanduser()
        .resolve()
    )


class Database:
    def __init__(self, filename=None):
        self.filename = (
            Path(filename).expanduser().resolve() if filename else default_path()
        )
        self.filename.parent.mkdir(parents=True, exist_ok=True)
        with self.open() as connection:
            connection.executescript(DDL)

    @contextmanager
    def open(self, writing=False):
        connection = sqlite3.connect(self.filename, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            if writing:
                connection.execute("BEGIN IMMEDIATE")
            yield connection
            if writing:
                connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def empty(self):
        with self.open() as connection:
            return all(
                connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
                for table in (
                    "titles",
                    "copies",
                    "collections",
                    "events",
                    "preferences",
                )
            )

    def demo(self):
        with self.open() as connection:
            row = connection.execute(
                "SELECT value FROM preferences WHERE name='demo'"
            ).fetchone()
            return bool(row and row[0] == "true")


def event(connection, title_id, title, action, description):
    connection.execute(
        "INSERT INTO events(title_id,title,action,description) VALUES (?,?,?,?)",
        (title_id, title, action, description),
    )

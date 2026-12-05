"""Versioned SQLite storage for private account data. Every row belongs to one user."""
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("STELLA_ACCOUNTS_DB")
               or Path(__file__).resolve().parent.parent / ".runtime" / "stella-accounts.sqlite")

# Append a new tuple to change the schema. Never edit one that has been released.
MIGRATIONS = (
    (
        """CREATE TABLE users (
            id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password TEXT NOT NULL,
            save_history INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL)""",
        # Invitations have no user. Password resets name the user they were issued for.
        """CREATE TABLE codes (
            hash TEXT PRIMARY KEY, user_id TEXT REFERENCES users(id) ON DELETE CASCADE,
            expires INTEGER NOT NULL)""",
        """CREATE TABLE sessions (
            hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            started INTEGER NOT NULL, expires INTEGER NOT NULL)""",
        "CREATE INDEX sessions_user ON sessions(user_id)",
        "CREATE TABLE attempts (username TEXT NOT NULL, at INTEGER NOT NULL)",
        "CREATE INDEX attempts_username ON attempts(username, at)",
        """CREATE TABLE profiles (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            data TEXT NOT NULL, updated INTEGER NOT NULL)""",
        "CREATE INDEX profiles_user ON profiles(user_id)",
        """CREATE TABLE conversations (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            character TEXT NOT NULL, title TEXT NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL)""",
        "CREATE INDEX conversations_owner ON conversations(user_id, character, updated)",
        """CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role TEXT NOT NULL CHECK (role IN ('user', 'assistant')), content TEXT NOT NULL,
            consultation TEXT, incomplete INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL)""",
        "CREATE INDEX messages_conversation ON messages(conversation_id, id)",
    ),
    # Counts withdrawals of history consent, so a turn cannot be saved under a later consent.
    ("ALTER TABLE users ADD COLUMN withdrawals INTEGER NOT NULL DEFAULT 0",),
)


def migrate(db):
    """Bring the schema up to date. Each run applies completely or not at all."""
    if db.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS):
        return
    db.execute("BEGIN IMMEDIATE")
    try:
        # Another process may have migrated while this one waited for the lock.
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > len(MIGRATIONS):
            raise RuntimeError("The account database was created by a newer version of Stella.")
        for statements in MIGRATIONS[version:]:
            for statement in statements:
                db.execute(statement)
        db.execute(f"PRAGMA user_version = {len(MIGRATIONS)}")
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def open_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        # Overwrite deleted personal data instead of leaving it in free pages.
        db.execute("PRAGMA secure_delete = ON")
        migrate(db)
    except BaseException:
        db.close()
        raise
    return db


@contextmanager
def transaction():
    """A write transaction. Any exception, including an HTTP error, rolls everything back."""
    with closing(open_database()) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            yield db
        except BaseException:
            db.execute("ROLLBACK")
            raise
        db.execute("COMMIT")


def query(sql, *values):
    with closing(open_database()) as db:
        return db.execute(sql, values).fetchall()


def read_only(path):
    return sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)


def verify(path):
    """Raise unless ``path`` is an intact account database this version can read."""
    with closing(read_only(path)) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("The database failed its integrity check.")
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        if not {"users", "sessions", "codes"} <= tables or not 1 <= db.execute("PRAGMA user_version").fetchone()[0] <= len(MIGRATIONS):
            raise ValueError("This is not an account database supported by this version of Stella.")


def backup(target):
    """Write a consistent copy while the service may be running. Never overwrites a file."""
    target = Path(target)
    if target.exists():
        raise FileExistsError(f"{target} already exists.")
    with closing(open_database()) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
    verify(target)


def restore(source):
    """Replace the live contents with a verified backup. Stop the service first."""
    verify(source)
    with closing(read_only(source)) as saved, closing(open_database()) as live:
        saved.backup(live)
        migrate(live)
        # Sessions and codes revoked since the backup must not become valid again.
        live.execute("DELETE FROM sessions")
        live.execute("DELETE FROM codes")

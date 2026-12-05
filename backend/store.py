"""Versioned SQLite storage for private account data. Every row belongs to one user.

A second file beside the database, the erasure record, lists the ids of deleted records. Backups
do not contain it, so restoring one cannot bring back what its owner deleted. It holds no content.
"""
import hashlib
import os
import shutil
import sqlite3
import time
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


def erasure_path():
    return DB_PATH.with_name(DB_PATH.stem + "-erased.sqlite")


def open_database(path=None):
    path = Path(path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10, isolation_level=None)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        migrate(db)
        # Attached, so a deletion and its record are committed together.
        db.execute("ATTACH ? AS erasure", (str(erasure_path()),))
        # An id, or for a password the digest of the hash now in use.
        db.execute("""CREATE TABLE IF NOT EXISTS erasure.erased (
            kind TEXT NOT NULL, id TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', PRIMARY KEY (kind, id))""")
        # Overwrite deleted personal data instead of leaving it in free pages.
        db.execute("PRAGMA secure_delete = ON")
    except BaseException:
        db.close()
        raise
    return db


def erase(db, kind, ids):
    """Record deletions inside the transaction that makes them."""
    db.executemany("INSERT OR IGNORE INTO erasure.erased (kind, id) VALUES (?, ?)", [(kind, str(i)) for i in ids])


def fingerprint(password_hash):
    return hashlib.sha256(password_hash.encode()).hexdigest()


def password_changed(db, user_id, password_hash):
    """An older password in a backup must not work again after a reset."""
    db.execute("INSERT OR REPLACE INTO erasure.erased VALUES ('password', ?, ?)", (user_id, fingerprint(password_hash)))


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


def schema(db):
    return {tuple(row) for row in db.execute("SELECT type, name, sql FROM main.sqlite_master WHERE name NOT LIKE 'sqlite_%'")}


def verify(path):
    """Raise unless ``path`` is an intact account database with exactly the schema its version should have."""
    with closing(read_only(path)) as db, closing(sqlite3.connect(":memory:")) as expected:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("The database failed its integrity check.")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        for statements in MIGRATIONS[:version]:
            for statement in statements:
                expected.execute(statement)
        if not 1 <= version <= len(MIGRATIONS) or schema(db) != schema(expected):
            raise ValueError("This is not an account database supported by this version of Stella.")


def backup(target):
    """Write a consistent copy while the service may be running. Never overwrites a file."""
    target = Path(target)
    if target.exists():
        raise FileExistsError(f"{target} already exists.")
    with closing(open_database()) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
    verify(target)


def message_sequence(db):
    row = db.execute("SELECT seq FROM main.sqlite_sequence WHERE name = 'messages'").fetchone()
    return row[0] if row else 0


def prepare_restore(db, last_message):
    """Apply later deletions and password resets to a copy of a backup, and withdraw what a backup cannot vouch for."""
    with_ids = "SELECT id FROM erasure.erased WHERE kind = ?"
    db.execute("BEGIN IMMEDIATE")
    removed = {}
    for kind, table in (("user", "users"), ("profile", "profiles"), ("conversation", "conversations")):
        removed[kind] = db.execute(f"DELETE FROM {table} WHERE id IN ({with_ids})", (kind,)).rowcount
    removed["message"] = db.execute(
        f"DELETE FROM messages WHERE CAST(id AS TEXT) IN ({with_ids})", ("message",)).rowcount
    removed["password"] = 0
    for user_id, current in db.execute("SELECT id, detail FROM erasure.erased WHERE kind = 'password'").fetchall():
        row = db.execute("SELECT password FROM users WHERE id = ?", (user_id,)).fetchone()
        if row and fingerprint(row["password"]) != current:
            # An empty hash matches no password. The operator issues a reset code.
            removed["password"] += db.execute("UPDATE users SET password = '' WHERE id = ?", (user_id,)).rowcount
    db.execute("DELETE FROM sessions")
    db.execute("DELETE FROM codes")
    db.execute("UPDATE users SET save_history = 0, withdrawals = withdrawals + 1")
    # A new message must never receive the id of an erased one.
    erased = db.execute("SELECT max(CAST(id AS INTEGER)) FROM erasure.erased WHERE kind = 'message'").fetchone()[0] or 0
    last = max(last_message, erased, message_sequence(db))
    db.execute("DELETE FROM main.sqlite_sequence WHERE name = 'messages'")
    db.execute("INSERT INTO main.sqlite_sequence (name, seq) VALUES ('messages', ?)", (last,))
    db.execute("COMMIT")
    return removed


def restore(source):
    """Replace the live accounts with a verified backup. Stop the service first.

    The new file is prepared and checked beside the live one, then swapped in. Returns the path of the
    replaced database or None, how many records later deletions and password resets changed, and
    whether an erasure record was there to apply.
    """
    verify(source)
    record_found = erasure_path().exists()
    stamp = f"{time.strftime('%Y%m%d-%H%M%S')}-{os.urandom(2).hex()}"
    staged, previous = (DB_PATH.with_name(f"{DB_PATH.stem}-{name}-{stamp}.sqlite") for name in ("restoring", "before-restore"))
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    journal = Path(f"{DB_PATH}-journal")
    last_message = 0
    if DB_PATH.exists():
        try:
            with closing(open_database()) as live:
                last_message = message_sequence(live)
        except (sqlite3.DatabaseError, RuntimeError):
            pass  # A damaged database is a reason to restore. It is still kept below.
    try:
        with closing(read_only(source)) as saved, closing(sqlite3.connect(staged)) as copy:
            saved.backup(copy)
        with closing(open_database(staged)) as db:
            removed = prepare_restore(db, last_message)
        verify(staged)
        if DB_PATH.exists():
            shutil.copy2(DB_PATH, previous)
        if journal.exists():  # It belongs to the replaced file and must not be applied to the new one.
            os.replace(journal, f"{previous}-journal")
        os.replace(staged, DB_PATH)
    finally:
        staged.unlink(missing_ok=True)
    return (previous if previous.exists() else None), removed, record_found

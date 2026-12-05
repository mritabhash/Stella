"""Invited accounts, bearer sessions, saved birth profiles and opt-in conversation history.

Ownership is enforced in SQL: every private query includes the authenticated user's id, and
conversation queries also include the character. Another owner's id behaves like a missing one.
"""
import hashlib
import json
import logging
import os
import secrets
import sqlite3
import threading
import time
import uuid
from collections import defaultdict, deque
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from . import store
from .app import TOKEN
from .consultation import BirthProfile

DAY = 86400
SESSION_IDLE, SESSION_LIFETIME = 7 * DAY, 30 * DAY
INVITE_LIFETIME, RESET_LIFETIME = 14 * DAY, 3600
ATTEMPT_LIMIT, ATTEMPT_WINDOW = 5, 900
CHAT_LIMIT, CHAT_WINDOW = 20, 60
MAX_PROFILES, MAX_CONVERSATIONS, MAX_MESSAGES = 50, 200, 1000
# Development keeps the anonymous local chat. A beta deployment sets STELLA_REQUIRE_LOGIN=1.
REQUIRE_LOGIN = os.environ.get("STELLA_REQUIRE_LOGIN") == "1"
Character = Literal["stella", "rhea"]
log = logging.getLogger("stella.accounts")


def now():
    return int(time.time())


def digest(secret):
    # Codes and tokens carry 256 random bits, so a fast hash is sufficient for them.
    return hashlib.sha256(secret.encode()).hexdigest()


# Passwords. These scrypt costs are an OWASP-recommended minimum and use 32 MiB, so only two run at once.
SCRYPT = (2**15, 8, 3)
_hashing = threading.BoundedSemaphore(2)


def _scrypt(password, salt, n, r, p):
    if not _hashing.acquire(timeout=10):
        raise HTTPException(503, "Sign-in is busy. Please retry.")
    try:
        return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, maxmem=64 * 2**20)
    finally:
        _hashing.release()


def hash_password(password):
    """The costs are stored with each hash, so raising them later keeps existing passwords valid."""
    salt = secrets.token_bytes(16)
    return "$".join(["scrypt", *map(str, SCRYPT), salt.hex(), _scrypt(password, salt, *SCRYPT).hex()])


def password_matches(password, stored):
    if not stored:  # An unknown user, or a password withdrawn by a restore, costs the same work as a known one.
        _scrypt(password, bytes(16), *SCRYPT)
        return False
    _, n, r, p, salt, expected = stored.split("$")
    return secrets.compare_digest(_scrypt(password, bytes.fromhex(salt), int(n), int(r), int(p)), bytes.fromhex(expected))


def check_password(username, password):
    """Return the matching user row. Failures count towards a temporary per-username limit."""
    with store.transaction() as db:
        db.execute("DELETE FROM attempts WHERE at <= ?", (now() - ATTEMPT_WINDOW,))
        recent = db.execute("SELECT count(*) FROM attempts WHERE username = ?", (username,)).fetchone()[0]
        if recent >= ATTEMPT_LIMIT:
            raise HTTPException(429, "Too many attempts. Please try again later.",
                                headers={"Retry-After": str(ATTEMPT_WINDOW)})
        # Count before hashing so parallel guesses cannot pass the limit together.
        attempt = db.execute("INSERT INTO attempts VALUES (?, ?)", (username, now())).lastrowid
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if not password_matches(password, user["password"] if user else None):
        raise HTTPException(401, "Incorrect username or password.")
    with store.transaction() as db:
        db.execute("DELETE FROM attempts WHERE rowid = ?", (attempt,))
    return user


def issue_code(username=None):
    """Create a one-time invitation, or a password reset when ``username`` is given."""
    code = secrets.token_urlsafe(32)
    with store.transaction() as db:
        db.execute("DELETE FROM codes WHERE expires <= ?", (now(),))
        user_id = None
        if username is not None:
            user = db.execute("SELECT id FROM users WHERE username = ?", (username.lower(),)).fetchone()
            if not user:
                raise LookupError("No account has that username.")
            user_id = user["id"]
            db.execute("DELETE FROM codes WHERE user_id = ?", (user_id,))
        expires = now() + (RESET_LIFETIME if user_id else INVITE_LIFETIME)
        db.execute("INSERT INTO codes VALUES (?, ?, ?)", (digest(code), user_id, expires))
    return code


def start_session(db, user_id):
    token, started = secrets.token_urlsafe(32), now()
    db.execute("DELETE FROM sessions WHERE expires <= ?", (started,))
    db.execute("INSERT INTO sessions VALUES (?, ?, ?, ?)", (digest(token), user_id, started, started + SESSION_IDLE))
    return {"token": token, "expires_at": started + SESSION_IDLE}


# Request authentication

def service_caller(x_stella_token: str = Header(default="")):
    if not secrets.compare_digest(x_stella_token.encode(), TOKEN.encode()):
        raise HTTPException(401, "Local service credential required.")


def authenticate(authorization):
    """Return the session's user row, or raise 401. There is no anonymous fallback."""
    scheme, _, token = authorization.partition(" ")
    rows = store.query("""SELECT users.*, sessions.hash AS session FROM sessions JOIN users ON users.id = sessions.user_id
                          WHERE sessions.hash = ? AND sessions.expires > ?""", digest(token), now())
    if scheme.lower() != "bearer" or not rows:
        raise HTTPException(401, "Please sign in again.", headers={"WWW-Authenticate": "Bearer"})
    return rows[0]


def signed_in(authorization: str = Header(default="")):
    return authenticate(authorization)


User = Annotated[sqlite3.Row, Depends(signed_in)]
router = APIRouter(prefix="/api/account", dependencies=[Depends(service_caller)])

Username = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,31}$")]
NewPassword = Annotated[str, Field(min_length=10, max_length=200)]
Code = Annotated[str, Field(min_length=1, max_length=100)]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Registration(Body):
    invite: Code
    username: Username
    password: NewPassword


class Login(Body):
    username: Username
    password: str = Field(max_length=200)


class Reset(Body):
    code: Code
    password: NewPassword


class Confirmation(Body):
    password: str = Field(max_length=200)


class Preferences(Body):
    save_history: bool


class NewConversation(Body):
    title: str = Field(min_length=1, max_length=80)


class ProfileInput(BirthProfile):
    """A birth profile whose id is assigned by the server."""
    id: Literal[""] = ""


# Accounts and sessions

@router.post("/register", status_code=201)
def register(body: Registration):
    live = "hash = ? AND user_id IS NULL AND expires > ?"
    if not store.query("SELECT 1 FROM codes WHERE " + live, digest(body.invite), now()):
        raise HTTPException(403, "This invitation is invalid or has expired.")
    password, user_id = hash_password(body.password), str(uuid.uuid4())
    with store.transaction() as db:
        if not db.execute("DELETE FROM codes WHERE " + live, (digest(body.invite), now())).rowcount:
            raise HTTPException(403, "This invitation is invalid or has expired.")
        try:
            db.execute("INSERT INTO users (id, username, password, created) VALUES (?, ?, ?, ?)",
                       (user_id, body.username, password, now()))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "That username is taken.")  # The invitation stays usable.
        return start_session(db, user_id)


@router.post("/login")
def login(body: Login):
    user = check_password(body.username, body.password)
    with store.transaction() as db:
        # A reset may have completed while the old password was being checked.
        if not db.execute("SELECT 1 FROM users WHERE id = ? AND password = ?", (user["id"], user["password"])).fetchone():
            raise HTTPException(401, "Incorrect username or password.")
        return start_session(db, user["id"])


@router.post("/reset")
def reset_password(body: Reset):
    live = "hash = ? AND user_id IS NOT NULL AND expires > ?"
    if not store.query("SELECT 1 FROM codes WHERE " + live, digest(body.code), now()):
        raise HTTPException(403, "This reset code is invalid or has expired.")
    password = hash_password(body.password)
    with store.transaction() as db:
        code = db.execute("SELECT user_id FROM codes WHERE " + live, (digest(body.code), now())).fetchone()
        if not code:
            raise HTTPException(403, "This reset code is invalid or has expired.")
        user_id = code["user_id"]
        db.execute("UPDATE users SET password = ? WHERE id = ?", (password, user_id))
        store.password_changed(db, user_id, password)
        db.execute("DELETE FROM codes WHERE user_id = ?", (user_id,))
        db.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        db.execute("DELETE FROM attempts WHERE username = (SELECT username FROM users WHERE id = ?)", (user_id,))
        return start_session(db, user_id)


@router.post("/renew")
def renew(user: User):
    """Exchange the current token for a new one. The old token stops working."""
    token = secrets.token_urlsafe(32)
    with store.transaction() as db:
        session = db.execute("SELECT started FROM sessions WHERE hash = ?", (user["session"],)).fetchone()
        if not session:
            raise HTTPException(401, "Please sign in again.")
        expires = min(now() + SESSION_IDLE, session["started"] + SESSION_LIFETIME)
        db.execute("UPDATE sessions SET hash = ?, expires = ? WHERE hash = ?", (digest(token), expires, user["session"]))
    return {"token": token, "expires_at": expires}


@router.post("/logout", status_code=204)
def logout(user: User, everywhere: bool = False):
    with store.transaction() as db:
        if everywhere:
            db.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
        else:
            db.execute("DELETE FROM sessions WHERE hash = ?", (user["session"],))


@router.get("")
def account(user: User):
    return {"username": user["username"], "save_history": bool(user["save_history"]), "created": user["created"]}


@router.patch("")
def update_account(body: Preferences, user: User):
    """Turning history off stops saving immediately, including replies under way. Existing conversations stay until deleted."""
    with store.transaction() as db:
        db.execute("UPDATE users SET save_history = ?, withdrawals = withdrawals + ? WHERE id = ?",
                   (body.save_history, not body.save_history, user["id"]))
    return {"username": user["username"], "save_history": body.save_history, "created": user["created"]}


@router.post("/delete", status_code=204)
def delete_account(body: Confirmation, user: User):
    check_password(user["username"], body.password)
    with store.transaction() as db:
        db.execute("DELETE FROM users WHERE id = ?", (user["id"],))
        store.erase(db, "user", [user["id"]])


@router.get("/export")
def export(user: User, response: Response):
    response.headers["Cache-Control"] = "no-store"
    conversations = store.query("SELECT * FROM conversations WHERE user_id = ? ORDER BY created", user["id"])
    return {"account": account(user), "profiles": list_profiles(user),
            "conversations": [{**summary(c), "character": c["character"], "messages": messages(c["id"])} for c in conversations]}


# Birth profiles

def saved_profile(user_id, profile_id):
    rows = store.query("SELECT id, data FROM profiles WHERE id = ? AND user_id = ?", profile_id, user_id)
    if not rows:
        raise HTTPException(404, "Profile not found.")
    return BirthProfile(**{**json.loads(rows[0]["data"]), "id": rows[0]["id"]})


@router.get("/profiles")
def list_profiles(user: User):
    rows = store.query("SELECT id, data FROM profiles WHERE user_id = ? ORDER BY rowid", user["id"])
    return [{**json.loads(row["data"]), "id": row["id"]} for row in rows]


@router.post("/profiles", status_code=201)
def create_profile(body: ProfileInput, user: User):
    profile_id = str(uuid.uuid4())
    with store.transaction() as db:
        if db.execute("SELECT count(*) FROM profiles WHERE user_id = ?", (user["id"],)).fetchone()[0] >= MAX_PROFILES:
            raise HTTPException(409, f"An account can hold {MAX_PROFILES} profiles.")
        db.execute("INSERT INTO profiles VALUES (?, ?, ?, ?)", (profile_id, user["id"], body.model_dump_json(), now()))
    return saved_profile(user["id"], profile_id)


@router.put("/profiles/{profile_id}")
def replace_profile(profile_id: str, body: ProfileInput, user: User):
    """A corrected profile has a new revision, so chat discards state based on the old one."""
    with store.transaction() as db:
        if not db.execute("UPDATE profiles SET data = ?, updated = ? WHERE id = ? AND user_id = ?",
                          (body.model_dump_json(), now(), profile_id, user["id"])).rowcount:
            raise HTTPException(404, "Profile not found.")
    return saved_profile(user["id"], profile_id)


@router.delete("/profiles/{profile_id}", status_code=204)
def delete_profile(profile_id: str, user: User):
    with store.transaction() as db:
        if not db.execute("DELETE FROM profiles WHERE id = ? AND user_id = ?", (profile_id, user["id"])).rowcount:
            raise HTTPException(404, "Profile not found.")
        store.erase(db, "profile", [profile_id])


# Conversation history

def summary(row):
    return {key: row[key] for key in ("id", "title", "created", "updated")}


def messages(conversation_id):
    """Callers must already have checked who owns the conversation."""
    return [{"id": m["id"], "role": m["role"], "content": m["content"], "created": m["created"],
             "incomplete": bool(m["incomplete"]), "consultation": json.loads(m["consultation"]) if m["consultation"] else None}
            for m in store.query("SELECT * FROM messages WHERE conversation_id = ? ORDER BY id", conversation_id)]


def owned_conversation(user_id, character, conversation_id):
    rows = store.query("SELECT * FROM conversations WHERE id = ? AND user_id = ? AND character = ?",
                       conversation_id, user_id, character)
    if not rows:
        raise HTTPException(404, "Conversation not found.")
    return rows[0]


@router.get("/characters/{character}/conversations")
def list_conversations(character: Character, user: User, limit: int = Query(50, ge=1, le=100),
                       offset: int = Query(0, ge=0, le=MAX_CONVERSATIONS)):
    return [summary(row) for row in store.query(
        "SELECT * FROM conversations WHERE user_id = ? AND character = ? ORDER BY updated DESC, rowid DESC LIMIT ? OFFSET ?",
        user["id"], character, limit, offset)]


@router.post("/characters/{character}/conversations", status_code=201)
def create_conversation(character: Character, body: NewConversation, user: User):
    conversation_id, created = str(uuid.uuid4()), now()
    with store.transaction() as db:
        consent = db.execute("SELECT save_history FROM users WHERE id = ?", (user["id"],)).fetchone()
        if not consent or not consent["save_history"]:
            raise HTTPException(409, "Turn on conversation history first.")
        if db.execute("SELECT count(*) FROM conversations WHERE user_id = ?", (user["id"],)).fetchone()[0] >= MAX_CONVERSATIONS:
            raise HTTPException(409, f"An account can hold {MAX_CONVERSATIONS} conversations.")
        db.execute("INSERT INTO conversations VALUES (?, ?, ?, ?, ?, ?)",
                   (conversation_id, user["id"], character, body.title, created, created))
    return {"id": conversation_id, "title": body.title, "created": created, "updated": created}


@router.get("/characters/{character}/conversations/{conversation_id}")
def read_conversation(character: Character, conversation_id: str, user: User):
    return {**summary(owned_conversation(user["id"], character, conversation_id)), "messages": messages(conversation_id)}


@router.delete("/characters/{character}/conversations/{conversation_id}", status_code=204)
def delete_conversation(character: Character, conversation_id: str, user: User):
    with store.transaction() as db:
        if not db.execute("DELETE FROM conversations WHERE id = ? AND user_id = ? AND character = ?",
                          (conversation_id, user["id"], character)).rowcount:
            raise HTTPException(404, "Conversation not found.")
        store.erase(db, "conversation", [conversation_id])


@router.delete("/characters/{character}/conversations/{conversation_id}/messages/{message_id}", status_code=204)
def delete_messages_from(character: Character, conversation_id: str, message_id: int, user: User):
    """Delete a message and everything after it, as editing or regenerating a turn requires."""
    with store.transaction() as db:
        target = db.execute("""SELECT 1 FROM messages m JOIN conversations c ON c.id = m.conversation_id
                               WHERE m.id = ? AND c.id = ? AND c.user_id = ? AND c.character = ?""",
                            (message_id, conversation_id, user["id"], character)).fetchone()
        if not target:
            raise HTTPException(404, "Message not found.")
        later = (conversation_id, message_id)
        store.erase(db, "message", [row["id"] for row in db.execute(
            "SELECT id FROM messages WHERE conversation_id = ? AND id >= ?", later).fetchall()])
        db.execute("DELETE FROM messages WHERE conversation_id = ? AND id >= ?", later)


# Chat integration

_chat_times = defaultdict(deque)


def limit_chat(user_id):
    """Bound one user's chat requests. The count is held by this single service process."""
    times, current = _chat_times[user_id], time.monotonic()
    while times and times[0] <= current - CHAT_WINDOW:
        times.popleft()
    if len(times) >= CHAT_LIMIT:
        raise HTTPException(429, "Please wait a moment before sending more messages.", headers={"Retry-After": str(CHAT_WINDOW)})
    times.append(current)


def require_writable(user, character, conversation_id):
    owned_conversation(user["id"], character, conversation_id)
    if not user["save_history"]:
        raise HTTPException(409, "Conversation history is turned off.")
    if store.query("SELECT count(*) FROM messages WHERE conversation_id = ?", conversation_id)[0][0] > MAX_MESSAGES - 2:
        raise HTTPException(409, "This conversation is full. Please start a new one.")


def record_turn(user, conversation_id, question, answer, consultation, incomplete):
    """Save one exchange, unless the user deleted the conversation or withdrew consent meanwhile.

    ``user`` is the row read when the request began. Consent given again since then covers only later turns.
    """
    with store.transaction() as db:
        if not db.execute("""SELECT 1 FROM conversations c JOIN users u ON u.id = c.user_id
                             WHERE c.id = ? AND u.id = ? AND u.save_history AND u.withdrawals = ?""",
                          (conversation_id, user["id"], user["withdrawals"])).fetchone():
            return
        # Several replies can pass require_writable together, so the limit is enforced again here.
        if db.execute("SELECT count(*) FROM messages WHERE conversation_id = ?", (conversation_id,)).fetchone()[0] > MAX_MESSAGES - 2:
            return
        add = "INSERT INTO messages (conversation_id, role, content, consultation, incomplete, created) VALUES (?, ?, ?, ?, ?, ?)"
        db.execute(add, (conversation_id, "user", question, None, 0, now()))
        if answer:
            db.execute(add, (conversation_id, "assistant", answer, consultation, incomplete, now()))
        db.execute("UPDATE conversations SET updated = ? WHERE id = ?", (now(), conversation_id))


async def recorded(chunks, user, conversation_id, question, consultation):
    """Relay a reply unchanged and save the part that was produced, even if the reader leaves."""
    answer, finished = [], False
    try:
        async for chunk in chunks:
            answer.append(chunk if isinstance(chunk, str) else bytes(chunk).decode())
            yield chunk
        finished = True
    finally:
        try:
            record_turn(user, conversation_id, question, "".join(answer), consultation if finished else None, not finished)
        except (sqlite3.Error, store.ErasureRecordError) as error:
            # The reply was already delivered. Log the failure without any private content.
            log.error("Could not save a conversation turn: %s", type(error).__name__)

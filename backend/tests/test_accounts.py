"""Accounts, ownership and consent, exercised through the real service with synthetic users."""
import asyncio
import base64
import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import accounts, conversation, store
from backend.app import TOKEN

client = TestClient(conversation.app)
PASSWORD = "correct horse battery"
BIRTH = dict(name="Fixture", date="1999-12-02", time="18:15", place="Kolkata")
CHATS = "/characters/stella/conversations"


@pytest.fixture(autouse=True)
def private_database(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "accounts.sqlite")
    monkeypatch.setattr(accounts, "REQUIRE_LOGIN", False)
    monkeypatch.setattr(accounts, "SCRYPT", (2**4, 8, 1))  # Real costs are covered separately.
    accounts._chat_times.clear()


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        value = 1_800_000_000
    monkeypatch.setattr(accounts, "now", lambda: Clock.value)
    return Clock


def call(method, path, token=None, service=TOKEN, **kwargs):
    headers = {"x-stella-token": service, **({"Authorization": f"Bearer {token}"} if token else {})}
    return client.request(method, "/api/account" + path, headers=headers, **kwargs)


def register(username):
    response = call("POST", "/register", json=dict(invite=accounts.issue_code(), username=username, password=PASSWORD))
    assert response.status_code == 201
    return response.json()["token"]


def login(username, password=PASSWORD):
    return call("POST", "/login", json=dict(username=username, password=password))


def chat(question, token=None, character="stella", **fields):
    headers = {"x-stella-token": TOKEN, **({"Authorization": f"Bearer {token}"} if token else {})}
    return client.post(f"/api/characters/{character}/chat", headers=headers,
                       json={"messages": [{"role": "user", "content": question}], **fields})


def new_chat(token, character="stella"):
    call("PATCH", "", token, json=dict(save_history=True))
    return call("POST", f"/characters/{character}/conversations", token, json=dict(title="Synthetic")).json()["id"]


# Registration, sign-in and sessions

def test_an_invitation_works_once():
    invite = accounts.issue_code()
    body = dict(invite=invite, username="Mitra", password=PASSWORD)
    assert call("POST", "/register", json={**body, "invite": "guess"}).status_code == 403
    assert call("POST", "/register", json=body).status_code == 201
    assert call("POST", "/register", json={**body, "username": "second"}).status_code == 403
    assert login("MITRA").status_code == 200


def test_concurrent_registrations_cannot_share_an_invitation():
    invite = accounts.issue_code()
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(lambda i: call("POST", "/register", json=dict(
            invite=invite, username=f"racer{i}", password=PASSWORD)).status_code, range(4)))
    assert sorted(codes) == [201, 403, 403, 403]


def test_a_taken_username_does_not_consume_the_invitation():
    register("mitra")
    body = dict(invite=accounts.issue_code(), username="mitra", password=PASSWORD)
    assert call("POST", "/register", json=body).status_code == 409
    assert call("POST", "/register", json={**body, "username": "rao"}).status_code == 201


def test_invitations_and_resets_are_not_interchangeable_and_expire(clock):
    register("mitra")
    reset, invite = accounts.issue_code("mitra"), accounts.issue_code()
    assert call("POST", "/register", json=dict(invite=reset, username="rao", password=PASSWORD)).status_code == 403
    assert call("POST", "/reset", json=dict(code=invite, password=PASSWORD)).status_code == 403
    clock.value += accounts.RESET_LIFETIME
    assert call("POST", "/reset", json=dict(code=reset, password=PASSWORD)).status_code == 403
    clock.value += accounts.INVITE_LIFETIME
    assert call("POST", "/register", json=dict(invite=invite, username="rao", password=PASSWORD)).status_code == 403


def test_configured_password_cost_and_later_changes(monkeypatch):
    monkeypatch.undo()
    assert accounts.SCRYPT == (2**15, 8, 3)
    stored = accounts.hash_password(PASSWORD)
    monkeypatch.setattr(accounts, "SCRYPT", (2**4, 8, 1))
    assert accounts.password_matches(PASSWORD, stored) and not accounts.password_matches(PASSWORD + "x", stored)
    assert accounts.hash_password(PASSWORD) != accounts.hash_password(PASSWORD)


def test_secrets_are_stored_only_as_hashes():
    token, code = register("mitra"), accounts.issue_code("mitra")
    raw = store.DB_PATH.read_bytes()
    assert b"mitra" in raw
    for secret in (token, code, PASSWORD):
        assert secret.encode() not in raw


def test_every_account_route_needs_the_service_credential_and_a_session():
    token = register("mitra")
    public = {"/api/account/register", "/api/account/login", "/api/account/reset"}
    checked = 0
    for route in accounts.router.routes:
        path = route.path.removeprefix("/api/account").format(
            character="stella", profile_id="x", conversation_id="x", message_id="1") if "{" in route.path else route.path.removeprefix("/api/account")
        for method in route.methods:
            assert call(method, path, token, service="wrong").status_code == 401, route.path
            if route.path not in public:
                assert call(method, path).status_code == 401, route.path
                assert call(method, path, "forged").status_code == 401, route.path
                checked += 1
    assert checked >= 15


def test_session_expiry_renewal_and_absolute_lifetime(clock):
    old = register("mitra")
    clock.value += accounts.SESSION_IDLE - 1
    renewed = call("POST", "/renew", old).json()["token"]
    assert call("GET", "", old).status_code == 401 and call("GET", "", renewed).status_code == 200
    start = clock.value - accounts.SESSION_IDLE + 1
    for _ in range(4):
        clock.value += accounts.SESSION_IDLE - 1
        response = call("POST", "/renew", renewed)
        if response.status_code == 401:
            break
        renewed = response.json()["token"]
        assert response.json()["expires_at"] <= start + accounts.SESSION_LIFETIME
    clock.value = start + accounts.SESSION_LIFETIME
    assert call("GET", "", renewed).status_code == 401


def test_logout_ends_one_session_or_all():
    first, second, third = register("mitra"), login("mitra").json()["token"], login("mitra").json()["token"]
    assert call("POST", "/logout", first).status_code == 204
    assert call("GET", "", first).status_code == 401 and call("GET", "", second).status_code == 200
    call("POST", "/logout?everywhere=true", second)
    assert call("GET", "", third).status_code == 401


def test_repeated_failures_are_limited_per_username(clock):
    register("mitra")
    register("rao")
    assert {login("mitra", "wrong password").status_code for _ in range(accounts.ATTEMPT_LIMIT)} == {401}
    assert login("mitra").status_code == 429
    assert login("rao").status_code == 200
    # An unknown username behaves identically, so responses do not reveal who has an account.
    assert [login("nobody", "wrong password").status_code for _ in range(accounts.ATTEMPT_LIMIT + 1)] == [401] * accounts.ATTEMPT_LIMIT + [429]
    clock.value += accounts.ATTEMPT_WINDOW
    assert login("mitra").status_code == 200


def test_password_reset_revokes_sessions_and_the_old_password():
    token, code = register("mitra"), accounts.issue_code("mitra")
    for _ in range(accounts.ATTEMPT_LIMIT):
        login("mitra", "wrong password")
    fresh = call("POST", "/reset", json=dict(code=code, password="a different secret"))
    assert fresh.status_code == 200 and call("GET", "", fresh.json()["token"]).status_code == 200
    assert call("GET", "", token).status_code == 401
    assert login("mitra").status_code == 401 and login("mitra", "a different secret").status_code == 200
    assert call("POST", "/reset", json=dict(code=code, password=PASSWORD)).status_code == 403


def test_validation_errors_do_not_echo_submitted_values():
    response = call("POST", "/register", json=dict(invite="x", username="mitra", password="hunter2"))
    assert response.status_code == 422 and "hunter2" not in response.text
    assert response.json()["detail"][0]["loc"] == ["body", "password"]


# Ownership

def test_users_cannot_reach_each_others_records():
    owner, other = register("owner"), register("other")
    profile = call("POST", "/profiles", owner, json=BIRTH).json()["id"]
    thread = new_chat(owner)
    call("PATCH", "", other, json=dict(save_history=True))
    assert chat("What is a tithi?", owner, conversation_id=thread).status_code == 200
    message = call("GET", f"{CHATS}/{thread}", owner).json()["messages"][0]["id"]

    assert call("GET", "/profiles", other).json() == [] and call("GET", CHATS, other).json() == []
    attempts = [call("PUT", f"/profiles/{profile}", other, json={**BIRTH, "name": "Overwritten"}), call("DELETE", f"/profiles/{profile}", other),
                call("GET", f"{CHATS}/{thread}", other), call("DELETE", f"{CHATS}/{thread}", other),
                call("DELETE", f"{CHATS}/{thread}/messages/{message}", other),
                chat("What Dasha am I in?", other, profile_id=profile),
                chat("Compare our charts", other, comparison_profile_id=profile),
                chat("What is a tithi?", other, conversation_id=thread)]
    assert [r.status_code for r in attempts] == [404] * len(attempts)
    # A stranger's id is indistinguishable from one that never existed.
    assert attempts[0].json() == call("PUT", "/profiles/missing", other, json=BIRTH).json()
    exported = call("GET", "/export", other).json()
    assert exported["profiles"] == [] and exported["conversations"] == []
    # A refused write must also leave the owner's data untouched.
    assert [p["name"] for p in call("GET", "/profiles", owner).json()] == ["Fixture"]
    assert len(call("GET", f"{CHATS}/{thread}", owner).json()["messages"]) == 2


def test_a_message_cannot_be_deleted_through_another_conversation():
    token = register("mitra")
    first, second = new_chat(token), new_chat(token)
    chat("What is a tithi?", token, conversation_id=first)
    chat("What is a karana?", token, conversation_id=second)
    message = call("GET", f"{CHATS}/{first}", token).json()["messages"][0]["id"]
    assert call("DELETE", f"{CHATS}/{second}/messages/{message}", token).status_code == 404
    for thread in (first, second):
        assert len(call("GET", f"{CHATS}/{thread}", token).json()["messages"]) == 2


def test_characters_do_not_share_conversations():
    token = register("mitra")
    rhea, stella = new_chat(token, "rhea"), new_chat(token)
    assert [c["id"] for c in call("GET", CHATS, token).json()] == [stella]
    assert call("GET", f"{CHATS}/{rhea}", token).status_code == 404
    assert call("DELETE", f"/characters/rhea/conversations/{stella}", token).status_code == 404
    assert chat("What is a tithi?", token, conversation_id=rhea).status_code == 404
    assert chat("What is a tithi?", token, "rhea", conversation_id=rhea).status_code == 403
    assert call("GET", "/characters/unknown/conversations", token).status_code == 422


# Profiles in chat

def test_chat_calculates_from_a_saved_profile_and_discards_state_after_a_correction():
    token = register("mitra")
    profile = call("POST", "/profiles", token, json=BIRTH).json()
    first = chat("What Dasha am I in?", token, profile_id=profile["id"])
    inline = chat("What Dasha am I in?", profile={**BIRTH, "id": profile["id"]})
    assert first.status_code == 200 and "18:15" in first.text and first.text == inline.text

    state = json.loads(base64.urlsafe_b64decode(first.headers["x-stella-consultation"]))
    followup = chat("When does it change?", token, profile_id=profile["id"], consultation=state)
    assert "Next Antardasha boundary" in followup.text
    assert call("PUT", f"/profiles/{profile['id']}", token, json={**BIRTH, "time": "06:40"}).status_code == 200
    corrected = chat("What Dasha am I in?", token, profile_id=profile["id"], consultation=state)
    assert "06:40" in corrected.text and "18:15" not in corrected.text
    renewed = json.loads(base64.urlsafe_b64decode(corrected.headers["x-stella-consultation"]))
    assert renewed["profile_revision"] != state["profile_revision"]


def test_saved_ids_need_a_valid_session_and_never_fall_back_to_anonymous():
    token = register("mitra")
    profile = call("POST", "/profiles", token, json=BIRTH).json()["id"]
    assert chat("What Dasha am I in?", profile_id=profile).status_code == 401
    assert chat("What is a tithi?", "forged").status_code == 401
    assert chat("What is a tithi?", token, profile_id=profile, profile={**BIRTH, "id": "x"}).status_code == 422
    call("DELETE", f"/profiles/{profile}", token)
    assert chat("What Dasha am I in?", token, profile_id=profile).status_code == 404


def test_profile_validation_and_limit(monkeypatch):
    token = register("mitra")
    assert call("POST", "/profiles", token, json={**BIRTH, "id": "chosen"}).status_code == 422
    assert call("POST", "/profiles", token, json={**BIRTH, "user_id": "someone"}).status_code == 422
    monkeypatch.setattr(accounts, "MAX_PROFILES", 1)
    assert [call("POST", "/profiles", token, json=BIRTH).status_code for _ in range(2)] == [201, 409]


def test_login_can_be_required_for_every_chat_service_route(monkeypatch):
    token = register("mitra")
    assert chat("What is a tithi?").status_code == 200
    monkeypatch.setattr(accounts, "REQUIRE_LOGIN", True)
    headers = {"x-stella-token": TOKEN}
    assert chat("What is a tithi?").status_code == 401
    assert client.get("/api/characters/stella/places?q=Kolkata", headers=headers).status_code == 401
    assert client.post("/api/characters/stella/transcribe", headers=headers, content=b"x").status_code == 401
    assert chat("What is a tithi?", token).status_code == 200


# Consent and history

def test_history_is_off_until_the_user_turns_it_on():
    token = register("mitra")
    assert call("GET", "", token).json()["save_history"] is False
    assert call("POST", CHATS, token, json=dict(title="x")).status_code == 409
    assert chat("What is a tithi?", token).status_code == 200
    assert store.query("SELECT count(*) FROM messages")[0][0] == 0


def test_a_saved_turn_keeps_its_continuation_state_and_order():
    token = register("mitra")
    thread = new_chat(token)
    profile = call("POST", "/profiles", token, json=BIRTH).json()["id"]
    reply = chat("What Dasha am I in?", token, profile_id=profile, conversation_id=thread)
    question, answer = call("GET", f"{CHATS}/{thread}", token).json()["messages"]
    assert (question["role"], question["content"]) == ("user", "What Dasha am I in?")
    assert answer["content"] == reply.text and not answer["incomplete"]
    assert answer["consultation"]["profile_id"] == profile
    resumed = chat("When does it change?", token, profile_id=profile, conversation_id=thread, consultation=answer["consultation"])
    assert "Next Antardasha boundary" in resumed.text
    # Editing the second question removes it and its answer.
    second = call("GET", f"{CHATS}/{thread}", token).json()["messages"][2]["id"]
    assert call("DELETE", f"{CHATS}/{thread}/messages/{second}", token).status_code == 204
    assert len(call("GET", f"{CHATS}/{thread}", token).json()["messages"]) == 2


def test_withdrawing_consent_stops_saving_and_keeps_deletion_available():
    token = register("mitra")
    thread = new_chat(token)
    chat("What is a tithi?", token, conversation_id=thread)
    call("PATCH", "", token, json=dict(save_history=False))
    assert chat("What is a karana?", token, conversation_id=thread).status_code == 409
    assert len(call("GET", f"{CHATS}/{thread}", token).json()["messages"]) == 2
    assert call("DELETE", f"{CHATS}/{thread}", token).status_code == 204


@pytest.mark.parametrize("change", ["interrupt", "delete", "withdraw", "withdraw and return"])
def test_changes_during_a_streamed_reply(change):
    token = register("mitra")
    thread = new_chat(token)
    user = accounts.authenticate(f"Bearer {token}")

    async def reply():
        yield "First part. "
        yield "Second part."

    async def run():
        stream = accounts.recorded(reply(), user, thread, "Question", '{"topic": "dasha"}')
        assert await anext(stream) == "First part. "
        if change == "interrupt":
            return await stream.aclose()
        if change == "delete":
            call("DELETE", f"{CHATS}/{thread}", token)
        else:
            call("PATCH", "", token, json=dict(save_history=False))
        if change == "withdraw and return":
            # The new consent covers later turns, not the one that was under way.
            call("PATCH", "", token, json=dict(save_history=True))
        assert [chunk async for chunk in stream] == ["Second part."]

    asyncio.run(run())
    saved = store.query("SELECT * FROM messages ORDER BY id")
    if change == "interrupt":
        assert [m["content"] for m in saved] == ["Question", "First part. "]
        assert saved[1]["incomplete"] == 1 and saved[1]["consultation"] is None
    else:
        assert saved == []


def test_a_failed_model_call_saves_nothing(monkeypatch):
    async def unavailable(self, request, **kwargs):
        raise httpx.ConnectError("model disabled in tests")
    monkeypatch.setattr(httpx.AsyncClient, "send", unavailable)
    token = register("mitra")
    thread = new_chat(token)
    assert chat("Tell me something kind.", token, conversation_id=thread).status_code == 503
    assert call("GET", f"{CHATS}/{thread}", token).json()["messages"] == []


def test_a_storage_failure_does_not_break_the_reply_or_log_content(monkeypatch, caplog):
    token = register("mitra")
    thread = new_chat(token)

    def fail(*args):
        raise sqlite3.OperationalError("disk full: private text")
    monkeypatch.setattr(accounts, "record_turn", fail)
    response = chat("What is a tithi?", token, conversation_id=thread)
    assert response.status_code == 200 and "12°" in response.text
    assert "OperationalError" in caplog.text and "private text" not in caplog.text


# Export, deletion and operations

def test_export_then_delete_account_removes_every_trace():
    token, other = register("mitra"), register("other")
    secret = dict(BIRTH, name="Distinctive Name")
    profile = call("POST", "/profiles", token, json=secret).json()["id"]
    call("POST", "/profiles", other, json=BIRTH)
    thread = new_chat(token)
    chat("What Dasha am I in?", token, profile_id=profile, conversation_id=thread)
    exported = call("GET", "/export", token)
    assert exported.headers["cache-control"] == "no-store"
    assert exported.json()["profiles"][0]["name"] == "Distinctive Name"
    assert len(exported.json()["conversations"][0]["messages"]) == 2 and "scrypt" not in exported.text

    assert call("POST", "/delete", token, json=dict(password="wrong password")).status_code == 401
    assert call("POST", "/delete", token, json=dict(password=PASSWORD)).status_code == 204
    assert call("GET", "", token).status_code == 401 and login("mitra").status_code == 401
    assert b"Distinctive Name" not in store.DB_PATH.read_bytes()
    assert len(call("GET", "/profiles", other).json()) == 1


def test_chat_requests_are_limited_per_user(monkeypatch):
    monkeypatch.setattr(accounts, "CHAT_LIMIT", 2)
    token, other = register("mitra"), register("other")
    assert [chat("What is a tithi?", token).status_code for _ in range(3)] == [200, 200, 429]
    assert chat("What is a tithi?", other).status_code == 200


def test_oversized_bodies_are_refused_with_or_without_a_declared_length():
    headers = {"x-stella-token": TOKEN, "content-type": "application/json"}
    url, big = "/api/characters/stella/chat", b" " * 3_600_000
    assert client.post(url, headers=headers, content=big).status_code == 413
    assert client.post(url, headers=headers, content=(big[:600_000] for _ in range(6))).status_code == 413


def test_backup_and_restore(tmp_path):
    token = register("mitra")
    call("POST", "/profiles", token, json=BIRTH)
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)
    with pytest.raises(FileExistsError):
        store.backup(copy)
    register("later")
    store.restore(copy)
    assert call("GET", "", token).status_code == 401  # Old sessions must not come back.
    assert login("later").status_code == 401
    assert len(call("GET", "/profiles", login("mitra").json()["token"]).json()) == 1

    (tmp_path / "bad.sqlite").write_bytes(b"not a database" * 100)
    with pytest.raises((ValueError, sqlite3.DatabaseError)):
        store.restore(tmp_path / "bad.sqlite")
    assert login("mitra").status_code == 200


def test_consent_withdrawn_while_the_answer_is_prepared(monkeypatch):
    token = register("mitra")
    thread = new_chat(token)
    original = conversation.answer

    async def answer(*args):
        for choice in (False, True):
            call("PATCH", "", token, json=dict(save_history=choice))
        return await original(*args)
    monkeypatch.setattr(conversation, "answer", answer)
    assert chat("What is a tithi?", token, conversation_id=thread).status_code == 200
    assert store.query("SELECT * FROM messages") == []
    monkeypatch.setattr(conversation, "answer", original)
    chat("What is a karana?", token, conversation_id=thread)
    assert len(store.query("SELECT * FROM messages")) == 2


def test_nothing_is_saved_while_history_is_off():
    token = register("mitra")
    thread = new_chat(token)
    call("PATCH", "", token, json=dict(save_history=False))
    accounts.record_turn(accounts.authenticate(f"Bearer {token}"), thread, "Question", "Answer", None, False)
    assert store.query("SELECT * FROM messages") == []


def test_repeating_the_same_consent_does_not_lose_a_turn():
    token = register("mitra")
    thread = new_chat(token)
    user = accounts.authenticate(f"Bearer {token}")
    call("PATCH", "", token, json=dict(save_history=True))
    accounts.record_turn(user, thread, "Question", "Answer", None, False)
    assert len(store.query("SELECT * FROM messages")) == 2


def test_a_version_1_database_and_backup_are_upgraded(tmp_path, monkeypatch):
    copy = tmp_path / "version1.sqlite"
    with monkeypatch.context() as old:
        old.setattr(store, "MIGRATIONS", store.MIGRATIONS[:1])
        with store.transaction() as db:
            db.execute("INSERT INTO users VALUES ('u1', 'mitra', ?, 1, 0)", (accounts.hash_password(PASSWORD),))
        store.backup(copy)
    for upgraded in (True, False):  # The live file first, then the restored backup, where history starts off.
        token = login("mitra").json()["token"]
        assert call("GET", "", token).json()["save_history"] is upgraded
        assert chat("What is a tithi?", token, conversation_id=new_chat(token)).status_code == 200
        assert len(store.query("SELECT * FROM messages")) == 2
        store.restore(copy)


def test_a_restore_does_not_undo_later_deletions_or_consent(tmp_path):
    mitra, rao = register("mitra"), register("rao")
    register("leaver")
    leaver = login("leaver").json()["token"]
    kept, dropped, other = new_chat(mitra), new_chat(mitra), new_chat(rao)
    for token, thread in ((mitra, kept), (mitra, kept), (mitra, dropped), (rao, other)):
        chat("What is a tithi?", token, conversation_id=thread)
    profiles = [call("POST", "/profiles", mitra, json=BIRTH).json()["id"] for _ in range(2)]
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)

    first, _, third, _ = [m["id"] for m in call("GET", f"{CHATS}/{kept}", mitra).json()["messages"]]
    assert call("DELETE", f"{CHATS}/{kept}/messages/{third}", mitra).status_code == 204
    call("DELETE", f"{CHATS}/{dropped}", mitra)
    call("DELETE", f"/profiles/{profiles[0]}", mitra)
    assert call("POST", "/delete", leaver, json=dict(password=PASSWORD)).status_code == 204
    call("PATCH", "", mitra, json=dict(save_history=False))
    chat("What is a karana?", rao, conversation_id=other)
    newest = store.query("SELECT max(id) FROM messages")[0][0]

    previous, changed = store.restore(copy)
    assert changed == dict(user=1, profile=1, conversation=1, message=2, password=0)
    assert login("leaver").status_code == 401
    mitra, rao = (login(name).json()["token"] for name in ("mitra", "rao"))
    assert [p["id"] for p in call("GET", "/profiles", mitra).json()] == profiles[1:]
    assert call("GET", f"{CHATS}/{dropped}", mitra).status_code == 404
    assert [m["id"] for m in call("GET", f"{CHATS}/{kept}", mitra).json()["messages"]] == [first, first + 1]
    assert len(call("GET", f"{CHATS}/{other}", rao).json()["messages"]) == 2  # Another user's history is complete.
    for token in (mitra, rao):
        assert call("GET", "", token).json()["save_history"] is False

    # Message ids are not reused, so a later restore cannot mistake a new message for an erased one.
    assert chat("What is a yoga in the panjika?", mitra, conversation_id=new_chat(mitra)).status_code == 200
    assert store.query("SELECT max(id) FROM messages")[0][0] == newest + 2
    later = tmp_path / "later.sqlite"
    store.backup(later)
    assert store.restore(later)[1]["message"] == 0
    # The replaced database is kept until the operator deletes it.
    with sqlite3.connect(previous) as db:
        assert db.execute("SELECT count(*) FROM messages").fetchone()[0] == 6
    db.close()


def test_a_password_replaced_after_the_backup_stays_replaced(tmp_path):
    register("mitra")
    register("rao")
    copy, later = tmp_path / "copy.sqlite", tmp_path / "later.sqlite"
    store.backup(copy)
    changed = "a different long password"
    call("POST", "/reset", json=dict(code=accounts.issue_code("mitra"), password=changed))
    store.backup(later)
    assert store.restore(later)[1]["password"] == 0  # This backup already has the new password.
    assert login("mitra", changed).status_code == 200
    assert store.restore(copy)[1]["password"] == 1
    for password in (PASSWORD, changed, ""):
        assert login("mitra", password).status_code == 401
    assert login("rao").status_code == 200
    assert call("POST", "/reset", json=dict(code=accounts.issue_code("mitra"), password=PASSWORD)).status_code == 200
    assert login("mitra").status_code == 200
    # That reset replaced the password in the second backup too.
    assert store.restore(later)[1]["password"] == 1


def test_a_refused_deletion_is_not_recorded():
    mitra, rao = register("mitra"), register("rao")
    thread, profile = new_chat(mitra), call("POST", "/profiles", mitra, json=BIRTH).json()["id"]
    chat("What is a tithi?", mitra, conversation_id=thread)
    message = store.query("SELECT min(id) FROM messages")[0][0]
    for path in (f"/profiles/{profile}", f"{CHATS}/{thread}", f"{CHATS}/{thread}/messages/{message}"):
        assert call("DELETE", path, rao).status_code == 404
    assert call("POST", "/delete", mitra, json=dict(password="wrong password")).status_code == 401
    assert store.query("SELECT * FROM erasure.erased") == []


@pytest.mark.parametrize("damage", [
    "DROP TABLE profiles", "ALTER TABLE messages DROP COLUMN incomplete", "DROP INDEX conversations_owner",
    "PRAGMA user_version = 1", "PRAGMA user_version = 99", "CREATE TRIGGER t AFTER INSERT ON users BEGIN DELETE FROM users; END"])
def test_a_backup_with_the_wrong_schema_is_refused(tmp_path, damage):
    token = register("mitra")
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)
    with sqlite3.connect(copy) as db:
        db.execute(damage)
    db.close()
    with pytest.raises(ValueError):
        store.restore(copy)
    assert call("GET", "", token).status_code == 200


def test_a_restore_that_fails_midway_changes_nothing(tmp_path, monkeypatch):
    token = register("mitra")
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)

    def fail(*_):
        raise sqlite3.OperationalError("disk full")
    monkeypatch.setattr(store, "prepare_restore", fail)
    with pytest.raises(sqlite3.OperationalError):
        store.restore(copy)
    assert call("GET", "", token).status_code == 200
    assert not [p.name for p in tmp_path.iterdir() if "restor" in p.name]


def test_codes_in_a_backup_do_not_work_after_a_restore(tmp_path):
    register("mitra")
    invite, reset = accounts.issue_code(), accounts.issue_code("mitra")
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)
    store.restore(copy)
    assert call("POST", "/register", json=dict(invite=invite, username="rao", password=PASSWORD)).status_code == 403
    assert call("POST", "/reset", json=dict(code=reset, password=PASSWORD)).status_code == 403


def test_a_journal_left_by_the_old_database_is_not_applied_to_the_new_one(tmp_path, monkeypatch):
    register("mitra")
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)
    original, journal = store.open_database, Path(f"{store.DB_PATH}-journal")
    journal.write_bytes(b"left over")

    def unreadable(path=None, **options):
        if path is None:
            raise sqlite3.DatabaseError("damaged")
        return original(path, **options)
    with monkeypatch.context() as damaged:
        damaged.setattr(store, "open_database", unreadable)
        # An unreadable database cannot vouch for the erasure record, so only the disaster procedure restores.
        with pytest.raises(store.ErasureRecordError):
            store.restore(copy)
        assert journal.exists()
        previous, _ = store.restore(copy, verified=False)
    assert not journal.exists() and Path(f"{previous}-journal").read_bytes() == b"left over"
    assert login("mitra").status_code == 401  # The disaster procedure withdraws every password.


def test_a_damaged_database_can_be_replaced(tmp_path):
    register("mitra")
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)
    store.DB_PATH.write_bytes(b"damaged" * 1000)
    Path(f"{store.DB_PATH}-journal").write_bytes(b"left over")
    with pytest.raises(store.ErasureRecordError):
        store.restore(copy)
    previous, changed = store.restore(copy, verified=False)
    assert previous.read_bytes().startswith(b"damaged") and not Path(f"{store.DB_PATH}-journal").exists()
    assert changed["password"] == 1 and login("mitra").status_code == 401
    assert call("POST", "/reset", json=dict(code=accounts.issue_code("mitra"), password=PASSWORD)).status_code == 200
    assert login("mitra").status_code == 200


def test_the_operator_commands_restore_in_separate_processes(tmp_path):
    def operator(*args):
        return subprocess.run([sys.executable, "scripts/manage_accounts.py", *map(str, args)], capture_output=True, text=True,
                              cwd=Path(__file__).parents[2], env={**os.environ, "STELLA_ACCOUNTS_DB": str(store.DB_PATH)})
    token = register("mitra")
    thread = new_chat(token)
    copy = tmp_path / "copy.sqlite"
    assert operator("backup", copy).returncode == 0
    call("DELETE", f"{CHATS}/{thread}", token)
    done = operator("restore", copy, "--replace-all-accounts")
    assert done.returncode == 0 and "1 conversations" in done.stdout and "before-restore" in done.stdout
    assert not done.stderr and call("GET", "", token).status_code == 401
    assert call("GET", f"{CHATS}/{thread}", login("mitra").json()["token"]).status_code == 404
    # Without its erasure record, a restore is refused before anything changes.
    record = tmp_path / "record-copy.sqlite"
    assert operator("copy-erasure-record", record).returncode == 0
    store.erasure_path().unlink()
    before = store.DB_PATH.read_bytes()
    done = operator("restore", copy, "--replace-all-accounts")
    assert done.returncode == 2 and "Nothing was changed" in done.stderr and "missing" in done.stderr
    assert store.DB_PATH.read_bytes() == before
    # Putting back the latest copy is enough.
    store.erasure_path().write_bytes(record.read_bytes())
    assert operator("restore", copy, "--replace-all-accounts").returncode == 0
    # The disaster procedure restores anyway, withdraws every password and says so.
    store.erasure_path().unlink()
    done = operator("restore", copy, "--replace-all-accounts", "--without-verified-erasure-record")
    assert done.returncode == 0 and "WARNING: restored without a verified erasure record" in done.stderr
    assert login("mitra").status_code == 401


def test_replies_finishing_together_cannot_pass_the_message_limit(monkeypatch):
    monkeypatch.setattr(accounts, "MAX_MESSAGES", 4)
    token = register("mitra")
    thread = new_chat(token)
    user = accounts.authenticate(f"Bearer {token}")
    accounts.require_writable(user, "stella", thread)
    for _ in range(3):  # All three were admitted before any was saved.
        accounts.record_turn(user, thread, "Question", "Answer", None, False)
    assert len(store.query("SELECT * FROM messages")) == 4


def test_a_failed_migration_leaves_the_previous_schema(monkeypatch):
    register("mitra")
    monkeypatch.setattr(store, "MIGRATIONS", (*store.MIGRATIONS, ("CREATE TABLE extra (id)", "NOT SQL")))
    with pytest.raises(sqlite3.OperationalError):
        store.query("SELECT 1")


def test_a_newer_database_is_refused(monkeypatch):
    register("mitra")
    monkeypatch.setattr(store, "MIGRATIONS", ())
    with pytest.raises(RuntimeError):
        store.query("SELECT 1")


# The erasure record must belong to these accounts and be current (Astra's account re-review).

def deleted_profile_and_reset(tmp_path):
    """A backup, then a deleted profile and a password reset that only the erasure record remembers."""
    token = register("mitra")
    profile = call("POST", "/profiles", token, json=BIRTH).json()["id"]
    copy = tmp_path / "copy.sqlite"
    store.backup(copy)
    call("DELETE", f"/profiles/{profile}", token)
    call("POST", "/reset", json=dict(code=accounts.issue_code("mitra"), password="a different long password"))
    return copy


def test_a_lost_record_is_not_silently_recreated_by_an_ordinary_read(tmp_path):
    # Astra's drill: lose the record, read the accounts, then restore the old backup.
    copy = deleted_profile_and_reset(tmp_path)
    store.erasure_path().unlink()
    response = TestClient(conversation.app, raise_server_exceptions=False).post(
        "/api/account/login", headers={"x-stella-token": TOKEN}, json=dict(username="mitra", password=PASSWORD))
    assert response.status_code == 503 and "unavailable" in response.text
    with pytest.raises(store.ErasureRecordError):
        store.query("SELECT 1")
    assert not store.erasure_path().exists()
    before = store.DB_PATH.read_bytes()
    with pytest.raises(store.ErasureRecordError, match="missing"):
        store.restore(copy)
    assert store.DB_PATH.read_bytes() == before and not store.erasure_path().exists()


def test_an_older_copy_of_the_record_is_refused(tmp_path):
    token = register("mitra")
    profile = call("POST", "/profiles", token, json=BIRTH).json()["id"]
    copy, old = tmp_path / "copy.sqlite", tmp_path / "old-record.sqlite"
    store.backup(copy)
    store.copy_record(old)
    call("DELETE", f"/profiles/{profile}", token)
    store.erasure_path().write_bytes(old.read_bytes())
    with pytest.raises(store.ErasureRecordError, match="older copy"):
        store.query("SELECT 1")
    with pytest.raises(store.ErasureRecordError):
        store.restore(copy)


def test_a_current_copy_of_the_record_can_be_put_back(tmp_path):
    copy = deleted_profile_and_reset(tmp_path)
    kept = tmp_path / "record.sqlite"
    store.copy_record(kept)
    with pytest.raises(FileExistsError):
        store.copy_record(kept)
    store.erasure_path().unlink()
    store.erasure_path().write_bytes(kept.read_bytes())
    _, changed = store.restore(copy)
    assert changed["profile"] == 1 and changed["password"] == 1
    assert login("mitra").status_code == 401 and login("mitra", "a different long password").status_code == 401


@pytest.mark.parametrize("replacement", ["blank", "empty file", "other accounts"])
def test_a_replaced_record_is_refused_and_left_untouched(tmp_path, monkeypatch, replacement):
    copy = deleted_profile_and_reset(tmp_path)
    record = store.erasure_path()
    if replacement == "other accounts":
        with monkeypatch.context() as other:
            other.setattr(store, "DB_PATH", tmp_path / "other" / "accounts.sqlite")
            rao = register("rao")
            for _ in range(5):  # More changes than ours, so only its identity gives it away.
                call("DELETE", f"/profiles/{call('POST', '/profiles', rao, json=BIRTH).json()['id']}", rao)
            elsewhere = store.erasure_path().read_bytes()
        record.write_bytes(elsewhere)
    else:
        record.unlink()
        if replacement == "blank":
            sqlite3.connect(record).execute("CREATE TABLE unrelated (x)").connection.close()
        else:
            record.write_bytes(b"")
    contents = record.read_bytes()
    with pytest.raises(store.ErasureRecordError):
        store.query("SELECT 1")
    with pytest.raises(store.ErasureRecordError):
        store.restore(copy)
    assert record.read_bytes() == contents


def test_a_backup_of_other_accounts_or_newer_than_the_record_is_refused(tmp_path):
    copy = deleted_profile_and_reset(tmp_path)
    for change, reason in (("UPDATE erasure_link SET record = 'another installation'", "belongs to another erasure record"),
                           ("UPDATE erasure_link SET sequence = sequence + 100", "newer than the erasure record")):
        changed = tmp_path / "changed.sqlite"
        changed.write_bytes(copy.read_bytes())
        with sqlite3.connect(changed) as db:
            db.execute(change)
        db.close()
        with pytest.raises(store.ErasureRecordError, match=reason):
            store.restore(changed)
        changed.unlink()
    assert login("mitra", "a different long password").status_code == 200


def test_the_disaster_procedure_withdraws_every_password(tmp_path):
    copy = deleted_profile_and_reset(tmp_path)
    register("rao")
    # With the record present, its deletions are still applied, but its freshness is unknown.
    _, changed = store.restore(copy, verified=False)
    assert changed["profile"] == 1 and changed["password"] == 1
    for name, password in (("mitra", PASSWORD), ("mitra", "a different long password")):
        assert login(name, password).status_code == 401
    # With the record lost, a new one is started, and the accounts work again after resets.
    store.erasure_path().unlink()
    _, changed = store.restore(copy, verified=False)
    assert changed["profile"] == 0 and store.erasure_path().exists()
    assert call("POST", "/reset", json=dict(code=accounts.issue_code("mitra"), password=PASSWORD)).status_code == 200
    assert login("mitra").status_code == 200
    store.backup(tmp_path / "after.sqlite")
    assert store.restore(tmp_path / "after.sqlite")[1]["password"] == 0


def test_the_disaster_procedure_refuses_another_installations_record(tmp_path, monkeypatch):
    copy = deleted_profile_and_reset(tmp_path)
    with monkeypatch.context() as other:
        other.setattr(store, "DB_PATH", tmp_path / "other" / "accounts.sqlite")
        register("rao")
        elsewhere = store.erasure_path().read_bytes()
    store.erasure_path().write_bytes(elsewhere)
    with pytest.raises(store.ErasureRecordError, match="other accounts"):
        store.restore(copy, verified=False)


def test_a_database_from_before_record_identities_adopts_its_record_but_never_a_missing_one(monkeypatch, tmp_path):
    with monkeypatch.context() as old:
        old.setattr(store, "MIGRATIONS", store.MIGRATIONS[:2])
        register("mitra")
    assert login("mitra").status_code == 200  # Upgraded, and linked to the record already beside it.
    assert store.query("SELECT count(*) FROM erasure_link")[0][0] == 1

    monkeypatch.setattr(store, "DB_PATH", tmp_path / "second" / "accounts.sqlite")
    with monkeypatch.context() as old:
        old.setattr(store, "MIGRATIONS", store.MIGRATIONS[:2])
        register("rao")
    store.erasure_path().unlink()
    with pytest.raises(store.ErasureRecordError):
        store.query("SELECT 1")


def test_every_deletion_and_reset_counts_in_the_record_and_the_database():
    token = register("mitra")
    profile = call("POST", "/profiles", token, json=BIRTH).json()["id"]
    def counts():
        return store.query("SELECT sequence FROM erasure.ledger")[0][0], store.query("SELECT sequence FROM erasure_link")[0][0]
    start = counts()
    call("DELETE", f"/profiles/{profile}", token)
    call("POST", "/reset", json=dict(code=accounts.issue_code("mitra"), password="a different long password"))
    assert counts() == (start[0] + 2, start[1] + 2) and start[0] == start[1]

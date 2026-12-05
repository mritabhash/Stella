"""The speech queue, with a stand-in worker that speaks the real worker's framing and needs no model."""
import asyncio
import sys

import pytest
from fastapi.testclient import TestClient

from backend import conversation, speech
from backend.app import TOKEN

# Clips are commands: "ok:text", "slow:seconds:text", "bad", "die", "hang" or "stale".
FAKE = r'''
import json, os, struct, sys, time
served = 0
while len(header := sys.stdin.buffer.read(8)) == 8:
    number, size = struct.unpack(">II", header)
    command, *rest = sys.stdin.buffer.read(size).decode().split(":")
    if command == "die":
        sys.exit(1)
    if command == "hang":
        time.sleep(60)
    if command == "slow":
        time.sleep(float(rest.pop(0)))
    served += 1
    if command == "stale":
        number -= 1
    reply = {"id": number, "error": "ValueError"} if command == "bad" else \
        {"id": number, "text": f"{':'.join(rest)}|{os.getpid()}|{served}", "language": "en"}
    sys.stdout.write(json.dumps(reply) + "\n")
    sys.stdout.flush()
'''


@pytest.fixture
def worker(tmp_path):
    script = tmp_path / "worker.py"
    script.write_text(FAKE)
    made = []

    def build(**options):
        made.append(speech.Transcriber(command=(sys.executable, str(script)), **options))
        return made[-1]
    yield build
    for transcriber in made:
        transcriber.stop()


def heard(result):
    text, pid, served = result["text"].split("|")
    return text, int(pid), int(served)


def test_recordings_arriving_together_all_wait_their_turn_with_one_loaded_worker(worker):
    transcriber = worker()

    async def scenario():
        return await asyncio.gather(*(transcriber.transcribe(f"slow:0.1:{n}".encode()) for n in range(5)))
    results = [heard(r) for r in asyncio.run(scenario())]
    assert [text for text, _, _ in results] == [str(n) for n in range(5)]
    assert len({pid for _, pid, _ in results}) == 1
    assert [served for *_, served in results] == [1, 2, 3, 4, 5]


def test_a_recording_beyond_the_queue_is_refused_and_the_others_are_served(worker):
    transcriber = worker(held=2)

    async def scenario():
        return await asyncio.gather(*(transcriber.transcribe(b"slow:0.2:x") for _ in range(3)), return_exceptions=True)
    results = asyncio.run(scenario())
    assert sum(isinstance(r, speech.Busy) for r in results) == 1
    assert sum(isinstance(r, dict) for r in results) == 2
    assert transcriber.count == 0


def test_an_unreadable_recording_is_reported_and_the_worker_keeps_its_model(worker):
    transcriber = worker()

    async def scenario():
        first = await transcriber.transcribe(b"ok:one")
        with pytest.raises(speech.Unreadable):
            await transcriber.transcribe(b"bad")
        return first, await transcriber.transcribe(b"ok:two")
    first, second = asyncio.run(scenario())
    assert heard(first)[1] == heard(second)[1]


def test_a_worker_that_stops_is_started_again_for_the_next_recording(worker):
    transcriber = worker()

    async def scenario():
        first = await transcriber.transcribe(b"ok:one")
        with pytest.raises(speech.Failed):
            await transcriber.transcribe(b"die")
        return first, await transcriber.transcribe(b"ok:two")
    first, second = asyncio.run(scenario())
    assert heard(second)[0] == "two" and heard(first)[1] != heard(second)[1]


def test_a_reply_to_another_recording_is_never_passed_on(worker):
    transcriber = worker()

    async def scenario():
        first = await transcriber.transcribe(b"ok:one")
        with pytest.raises(speech.Failed):
            await transcriber.transcribe(b"stale:wrong")
        return first, await transcriber.transcribe(b"ok:two")
    first, second = asyncio.run(scenario())
    assert heard(second)[0] == "two" and heard(first)[1] != heard(second)[1]


def test_a_worker_that_hangs_is_replaced(worker):
    transcriber = worker(timeout=.5)

    async def scenario():
        with pytest.raises(TimeoutError):
            await transcriber.transcribe(b"hang")
        return await transcriber.transcribe(b"ok:after")
    assert heard(asyncio.run(scenario()))[0] == "after"


def test_an_abandoned_recording_never_answers_the_next_one(worker):
    transcriber = worker()

    async def scenario():
        abandoned = asyncio.ensure_future(transcriber.transcribe(b"slow:0.5:first"))
        await asyncio.sleep(.2)
        abandoned.cancel()
        with pytest.raises(asyncio.CancelledError):
            await abandoned
        return await transcriber.transcribe(b"ok:second")
    assert heard(asyncio.run(scenario()))[0] == "second"


def test_a_worker_that_cannot_start_is_reported(tmp_path):
    transcriber = speech.Transcriber(command=(str(tmp_path / "missing.exe"),))
    with pytest.raises(speech.Failed):
        asyncio.run(transcriber.transcribe(b"ok:x"))


@pytest.mark.parametrize("error, status", [
    (speech.Busy(), 429), (speech.Unreadable("ValueError"), 422), (TimeoutError(), 504), (speech.Failed(), 503)])
def test_the_endpoint_reports_each_outcome(monkeypatch, error, status):
    async def fail(audio):
        raise error
    monkeypatch.setattr(conversation.transcriber, "transcribe", fail)
    response = TestClient(conversation.app).post(
        "/api/characters/stella/transcribe", headers={"x-stella-token": TOKEN}, content=b"clip")
    assert response.status_code == status


def test_the_endpoint_returns_the_transcript(monkeypatch):
    async def hear(audio):
        assert audio == b"clip"
        return {"text": "hello", "language": "en"}
    monkeypatch.setattr(conversation.transcriber, "transcribe", hear)
    response = TestClient(conversation.app).post(
        "/api/characters/stella/transcribe", headers={"x-stella-token": TOKEN}, content=b"clip")
    assert response.json() == {"text": "hello", "language": "en"}

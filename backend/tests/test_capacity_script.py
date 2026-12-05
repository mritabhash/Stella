"""The capacity measurement's synthetic inputs and scoring, without starting any service."""
import importlib.util
import json
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from backend.app import TOKEN
from backend.conversation import app

spec = importlib.util.spec_from_file_location("measure_capacity", Path(__file__).parents[2] / "scripts/measure_capacity.py")
capacity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(capacity)


def test_the_synthetic_picture_is_accepted_and_reaches_the_model(monkeypatch):
    sent = []

    async def capture(self, request, **kwargs):
        sent.append(json.loads(request.content))
        raise httpx.ConnectError("model disabled in tests")
    monkeypatch.setattr(httpx.AsyncClient, "send", capture)
    response = TestClient(app).post("/api/characters/stella/chat", headers={"x-stella-token": TOKEN}, json={
        "messages": [{"role": "user", "content": capacity.IMAGE[0][0]}], "language": "en", "image": capacity.synthetic_image()})
    # 503 means the picture passed validation and only the disabled model failed. A refused picture gives 422.
    assert response.status_code == 503
    [content] = [m["content"] for m in sent[0]["messages"] if isinstance(m["content"], list)]
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")


def test_every_workload_question_names_a_known_kind():
    for questions in capacity.WORKLOADS.values():
        assert questions and all(kind in capacity.KINDS and isinstance(personal, bool) for _, personal, kind in questions)
    assert {kind for *_, kind in capacity.WORKLOADS["media"]} == {"fast", "model", "image", "voice"}


def test_words_heard_compares_the_transcript_with_the_spoken_text():
    assert capacity.words_heard(capacity.SPOKEN.upper()) == 1
    assert capacity.words_heard("") == 0
    assert 0 < capacity.words_heard("Stella, what is the tithi") < 1


def test_a_refused_clip_is_counted_as_a_failure_not_an_answer():
    rows = [dict(kind="voice", status=200, first=2, total=2, characters=40, words_heard=.9),
            dict(kind="voice", status=429, first=None, total=.1, characters=0, words_heard=0)]
    result = capacity.summarise(rows)
    assert (result["answered"], result["failures"], result["lowest_share_of_words_heard"]) == (1, {"429": 1}, .9)

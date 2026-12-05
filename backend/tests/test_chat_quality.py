import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import TOKEN
from backend.chat_quality import CONTEXT_TOKENS, REPLY_TOKENS, estimated_tokens, fit_history, repetition_start, system_instruction
from backend.conversation import app


def test_reported_loop():
    assert repetition_start("Aap er "+"kono kono jago jay, "*8)==7
    assert repetition_start("চেষ্টা করুন। চেষ্টা করুন। চেষ্টা করুন।")==0
    assert repetition_start("How are you? I’m well. How are you feeling today?") is None


def test_language_names():
    assert "Answer in English" in system_instruction("en","How are you?")
    assert "Bangladeshi Bengali" in system_instruction("bn-BD","হ্যালো")


BENGALI = "সন্ধ্যাটা শান্ত ছিল আর নদীটা ধীরে বয়ে যাচ্ছিল। "


def turns(text, count=7):
    # Numbered sentences, because repeated replies are removed before trimming.
    return [{"role": ("user", "assistant")[i % 2],
             "content": f"{i} " + " ".join(f"{n}. {s}" for n, s in enumerate(text.split("। ")))} for i in range(count)]


@pytest.mark.parametrize("text, real", [
    # Token counts reported by the Qwen3-VL-4B server on 2026-12-05 for ten copies of each text.
    ("The evening was calm and the river moved slowly past the old houses.", 131),
    ("সন্ধ্যাটা শান্ত ছিল আর নদীটা পুরোনো বাড়িগুলোর পাশ দিয়ে ধীরে বয়ে যাচ্ছিল।", 850),
    ("Ami kal raate ghumote parini, mon ta khub kharap chilo.", 201),
    ("আজ ২০২৬-১২-০৫, সময় ১০:৩০, দাম ১২৩৪৫ টাকা!", 600),
    ("🙂🙏🌧️❤️ ok?? 12345 67890 ###", 210)])
def test_the_estimate_is_not_below_the_models_count(text, real):
    assert estimated_tokens(text * 10) >= real


def test_a_short_conversation_is_sent_whole():
    for text in ("The evening was calm. " * 10, BENGALI * 3):
        assert fit_history(turns(text), "instruction") == turns(text)


def test_a_long_bengali_conversation_keeps_its_latest_turns():
    messages = turns(BENGALI * 20)
    kept = fit_history(messages, "instruction")
    assert kept == messages[-len(kept):] and 1 <= len(kept) < 7 and kept[0]["role"] == "user"
    assert sum(estimated_tokens(m["content"]) for m in kept) + REPLY_TOKENS < CONTEXT_TOKENS
    shorter = turns(BENGALI * 8)
    assert len(fit_history(shorter, "instruction", image=True)) < len(fit_history(shorter, "instruction"))


def test_the_latest_message_is_never_dropped():
    messages = turns("অ" * 2390, 3)
    assert fit_history(messages, "x" * 9000, image=True) == messages[-1:]


@pytest.mark.parametrize("status, expected", [(400, 422), (500, 503)])
def test_a_message_the_model_refuses_is_not_reported_as_an_outage(monkeypatch, status, expected):
    sent = []

    async def send(self, request, **kwargs):
        sent.append(json.loads(request.content))
        return httpx.Response(status, request=request)
    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    response = TestClient(app).post("/api/characters/stella/chat", headers={"x-stella-token": TOKEN},
                                    json={"messages": turns(BENGALI * 20), "language": "bn-IN"})
    assert response.status_code == expected
    # The route trims the history before sending it.
    assert 2 <= len(sent[-1]["messages"]) < 7 and sent[-1]["messages"][-1]["content"].startswith("6 ")


def test_the_picture_allowance_covers_the_largest_measured_picture():
    # Measured with scripts/measure_image_tokens.py: the model's own count for pictures as the service sends them.
    from pathlib import Path
    from backend.chat_quality import IMAGE_TOKENS
    measured = json.loads((Path(__file__).parents[2] / "docs/development/evaluation/image_tokens.json").read_text())
    assert max(p["tokens"] for p in measured["pictures"]) <= IMAGE_TOKENS
    assert max(max(p["model_saw"]) for p in measured["pictures"]) == 1024


# The service refuses pictures above 12 million pixels, so these stay just under it.
@pytest.mark.parametrize("width, height", [(3464, 3464), (4000, 3000), (800, 3000)])
def test_a_large_picture_is_shrunk_to_the_measured_size_before_the_model_sees_it(monkeypatch, width, height):
    # The allowance holds only while no side of a picture sent to the model exceeds 1024 pixels.
    import base64
    import io
    from PIL import Image
    sent = []

    async def capture(self, request, **kwargs):
        sent.append(json.loads(request.content))
        raise httpx.ConnectError("model disabled in tests")
    monkeypatch.setattr(httpx.AsyncClient, "send", capture)
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), (90, 120, 200)).save(buffer, format="PNG")
    picture = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
    TestClient(app).post("/api/characters/stella/chat", headers={"x-stella-token": TOKEN}, json={
        "messages": [{"role": "user", "content": "What is this?"}], "language": "en", "image": picture})
    [content] = [m["content"] for m in sent[0]["messages"] if isinstance(m["content"], list)]
    data = base64.b64decode(content[1]["image_url"]["url"].split(",", 1)[1])
    with Image.open(io.BytesIO(data)) as seen:
        assert max(seen.size) == 1024 and abs(seen.width / seen.height - width / height) < .01

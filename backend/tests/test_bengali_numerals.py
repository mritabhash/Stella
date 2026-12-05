"""Bengali numerals and written dates and times, through the real chat endpoint. The language model is off:
every answer here comes from the calculation engines or a clarifying question."""
import base64
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import TOKEN
from backend.conversation import app

client = TestClient(app)
PROFILE = dict(id="fixture", name="Fixture", date="1999-12-02", time="18:15", place="Kolkata")


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    async def unavailable(self, request, **kwargs):
        raise httpx.ConnectError("model disabled in tests")
    monkeypatch.setattr(httpx.AsyncClient, "send", unavailable)


def send(*turns, language="bn-IN", **extra):
    roles = ["user", "assistant"] * len(turns)
    response = client.post("/api/characters/stella/chat", headers={"x-stella-token": TOKEN}, json={
        "messages": [{"role": role, "content": text} for role, text in zip(roles, turns)], "language": language, **extra})
    header = response.headers.get("x-stella-consultation")
    return response, json.loads(base64.urlsafe_b64decode(header)) if header else None


# Panjika lookup

@pytest.mark.parametrize("written", ["২০২৬-১২-০৫", "৫ ডিসেম্বর ২০২৬", "৫ই ডিসেম্বর, ২০২৬", "২০২৬ সালের ৫ ডিসেম্বর", "December 5, 2026"])
def test_a_panjika_date_in_any_written_form_gives_the_same_day(written):
    expected, _ = send("কলকাতার পঞ্জিকা 2026-12-05")
    response, _ = send(f"কলকাতার পঞ্জিকা {written}")
    assert response.status_code == 200 and "**Kolkata · 2026-12-05**" in expected.text
    assert response.text == expected.text


def test_bengali_numeral_iso_date_was_rejected_before():
    # Astra's finding: this exact form used to answer "Please use a valid date".
    response, _ = send("কলকাতার পঞ্জিকা ২০২৬-১২-০৫")
    assert "বৈধ তারিখ" not in response.text and "2026-12-05" in response.text


def test_a_numeric_date_that_reads_both_ways_is_asked_about_not_guessed():
    response, _ = send("কলকাতার পঞ্জিকা ০৫/১২/২০২৬")
    assert "৫ ডিসেম্বর ২০২৬" in response.text and "১২ মে ২০২৬" in response.text
    assert "তিথি ·" not in response.text
    unambiguous, _ = send("কলকাতার পঞ্জিকা ১৩/১২/২০২৬")
    assert "**Kolkata · 2026-12-13**" in unambiguous.text


def test_bengali_calendar_dates_and_impossible_dates_are_not_converted():
    response, _ = send("কলকাতার পঞ্জিকা ১৫ বৈশাখ ১৪৩৩")
    assert "বঙ্গাব্দ" in response.text and "তিথি ·" not in response.text
    response, _ = send("কলকাতার পঞ্জিকা ৩১ ফেব্রুয়ারি ২০২৬")
    assert "ক্যালেন্ডারে নেই" in response.text


# Birth chart from typed details

def test_a_birth_chart_from_a_written_bengali_date_and_time():
    expected, _ = send("জন্মছক কলকাতা ১৯৯৯-১২-০২ ১৪:৩০")
    response, _ = send("জন্মছক কলকাতা ১৯৯৯ সালের ২রা ডিসেম্বর দুপুর ২টা ৩০ মিনিটে")
    assert "1999-12-02T14:30" in response.text and response.text == expected.text


def test_a_birth_hour_without_morning_or_evening_is_asked_about_then_used():
    question = "জন্মছক কলকাতা ১৯৯৯ সালের ২রা ডিসেম্বর ২টা ৩০ মিনিটে"
    first, _ = send(question)
    assert "সকালের, না সন্ধ্যার" in first.text and "লগ্ন" not in first.text
    answer, _ = send(question, first.text, "দুপুর ২টা ৩০ মিনিট")
    assert "1999-12-02T14:30" in answer.text


# Correcting a saved profile's birth time

def test_a_birth_time_correction_written_in_bengali_words():
    _, state = send("আমার দশা কী?", profile=PROFILE)
    response, state = send("আসলে আমার জন্ম সন্ধ্যা ৬টা ৪০ মিনিটে।", profile=PROFILE, consultation=state)
    assert state["birth_time_override"] == "18:40:00" and "18:15 → 18:40" in response.text


def test_a_correction_without_morning_or_evening_changes_nothing_until_answered():
    _, state = send("আমার দশা কী?", profile=PROFILE)
    response, after = send("আসলে আমার জন্ম ৬টা ৪০ মিনিটে।", profile=PROFILE, consultation=state)
    assert "সকালের, না সন্ধ্যার" in response.text
    assert after["birth_time_override"] is None

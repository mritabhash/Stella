"""Glossary retrieval, character scope and citations, in isolation and through the chat endpoint."""

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import panjika_glossary as glossary
from backend.app import TOKEN
from backend.conversation import app, daily_reply
from backend.panjika_glossary import CLARIFY_BN, CLARIFY_EN, PASSAGES, glossary_reply, resolve_citation, retrieve

LINK = "[IMD · Rashtriya Panchanga](https://packolkata.imd.gov.in/panchang/en/explanation)"
TITHI, NAKSHATRA, KARANA, YOGA = ("panjika-glossary:" + c for c in ("tithi", "nakshatra", "karana", "yoga"))
PROFILE = dict(id="fixture", name="Fixture", date="1999-12-02", time="18:15", place="Kolkata")
client = TestClient(app)


def ids(question, character="stella"):
    return [p.id for p in retrieve(question, character)]


@pytest.fixture
def ask(monkeypatch):
    """Post to the real endpoint. A request that reaches the language model gets a 503."""
    async def unavailable(self, request, **kwargs):
        raise httpx.ConnectError("model disabled in tests")
    monkeypatch.setattr(httpx.AsyncClient, "send", unavailable)

    def post(question, character="stella", language="en", **extra):
        return client.post(f"/api/characters/{character}/chat", headers={"x-stella-token": TOKEN},
                           json={"messages": [{"role": "user", "content": question}], "language": language, **extra})
    return post


# Records and authorization

def test_record_ids_and_provenance_are_explicit():
    # These ids are permanent. Editing wording, aliases or sources must not change them.
    assert list(PASSAGES)[:4] == [TITHI, NAKSHATRA, KARANA, YOGA] and len(PASSAGES) == 20
    for passage in PASSAGES.values():
        assert passage.characters == {"stella"}
        assert passage.concept and passage.en and passage.bn
        assert passage.source_title and passage.source_url.startswith("https://")
        assert passage.authorship == "application-authored summary"


def test_stella_resolves_a_citation_to_the_retrieved_record():
    [passage] = retrieve("define karana", "stella")
    assert passage.concept == "karana" and resolve_citation(KARANA, "stella") is passage


@pytest.mark.parametrize("character", ["rhea", "unknown", "", "Stella", None])
def test_other_characters_cannot_retrieve_or_resolve(character):
    for passage in PASSAGES.values():
        assert resolve_citation(passage.id, character) is None
        assert retrieve(f"What is Panjika {passage.concept}?", character) == []
    assert glossary_reply("What is a nakshatra?", "en", character) is None
    assert glossary_reply("নক্ষত্র মানে কী?", "bn-IN", character) is None
    # Even the clarification would reveal that a Stella passage exists.
    assert glossary_reply("What is yoga?", "en", character) is None


def test_character_must_be_stated():
    with pytest.raises(TypeError):
        glossary_reply("What is a tithi?", "en")


def test_unknown_ids_and_words_return_nothing():
    assert resolve_citation("panjika-glossary:rahu", "stella") is None
    assert ids("rahu kalam") == [] and glossary_reply("What is a planet?", "en", "stella") is None


# Retrieval precision

@pytest.mark.parametrize("question", [
    "What is yogurt?", "What is a yogi?", "What is yoga exercise?", "What is hatha yoga?", "What is a yoga mat?",
    "অতিথি মানে কী?", "যোগাযোগ মানে কী?", "যোগ্যতা মানে কী?", "মনোযোগ মানে কী?", "যোগব্যায়াম কী?",
    "অনুকরণ মানে কী?", "নামকরণ মানে কী?", "করণীয় কী?", "করণ কারক কী?", "কারণ কী?",
])
def test_unrelated_words_do_not_match(question, ask):
    assert ids(question) == []
    response = ask(question)
    # Reaching the (disabled) model proves neither the glossary nor the calendar captured it.
    assert response.status_code == 503 and "x-stella-passages" not in response.headers


@pytest.mark.parametrize("question, expected", [
    ("তিথির মানে কী?", [TITHI]), ("নক্ষত্রের মানে কী?", [NAKSHATRA]), ("জন্মনক্ষত্র কী?", [NAKSHATRA]),
    ("করণ কী?", [KARANA]), ("পঞ্জিকার যোগ কী?", [YOGA]), ("What is Panjika yoga?", [YOGA]),
    ("Define tithi and yoga", [TITHI, YOGA]), ("Tithi mane ki? সহজ বাংলায় বলো।", [TITHI]),
    ("What does tithi mean?", [TITHI]), ("What are tithi and nakshatra?", [TITHI, NAKSHATRA]),
])
def test_supported_phrasings_retrieve_the_named_terms(question, expected, ask):
    assert ids(question) == expected
    assert ask(question).headers["x-stella-passages"] == ",".join(expected)


@pytest.mark.parametrize("question, reply", [
    ("What is yoga?", CLARIFY_EN), ("yoga mane ki", CLARIFY_EN), ("যোগ মানে কী?", CLARIFY_BN)])
def test_bare_yoga_is_clarified_without_a_citation(question, reply, ask):
    response = ask(question)
    assert response.status_code == 200 and response.text == reply
    assert "x-stella-passages" not in response.headers


# Answers through the chat endpoint

def test_english_definition_traces_back_to_its_record(ask):
    response = ask("What is a tithi?")
    assert response.status_code == 200
    assert response.text == ("Tithi measures the Moon’s progress relative to the Sun. "
                             "Each 12° of gain completes one tithi.\n\n" + LINK)
    passage = resolve_citation(response.headers["x-stella-passages"], "stella")
    assert passage.id == TITHI and passage.en in response.text
    assert "panjika-glossary" not in response.text


def test_bengali_definition(ask):
    response = ask("করণ মানে কী?", language="bn-IN")
    assert response.text == PASSAGES[KARANA].bn + "\n\n" + LINK


def test_two_terms_share_one_citation(ask):
    response = ask("What is tithi and karana?")
    assert PASSAGES[TITHI].en in response.text and PASSAGES[KARANA].en in response.text
    assert response.text.count(LINK) == 1 and response.text.endswith(LINK)


def test_citation_comes_from_the_retrieved_record(monkeypatch, ask):
    other = PASSAGES[KARANA].model_copy(update={
        "source_title": "Synthetic source", "source_url": "https://example.test/karana"})
    monkeypatch.setitem(glossary.PASSAGES, KARANA, other)
    link = "[Synthetic source](https://example.test/karana)"
    assert ask("What is a karana?").text == other.en + "\n\n" + link
    assert ask("What is tithi and karana?").text.endswith(LINK + "\n\n" + link)


def test_endpoint_refuses_other_characters(ask):
    for character in ("rhea", "unknown"):
        response = ask("What is a tithi?", character)
        assert response.status_code == 403 and "12°" not in response.text


# Calculations take precedence

@pytest.mark.parametrize("question", ["What is the tithi for Kolkata 2026-12-03?", "What is today's tithi in Kolkata?"])
def test_dated_request_uses_the_engine(question, ask):
    response = ask(question)
    assert response.headers["x-stella-activity"] == "panjika.result.ready"
    assert "Swiss Ephemeris" in response.text and "x-stella-passages" not in response.headers


@pytest.mark.parametrize("question", [
    "What is the tithi now in Kolkata?", "What is the tithi in Kolkata?", "What is the tithi on Friday?",
    "What is Rahul's nakshatra?", "What is the next tithi?", "How many tithis are left this year?", "What tithi is it when a child is born? Explain",
    "What is the current karana?", "What is the nakshatra of Rahul?", "What is my nakshatra?",
    "এখন তিথি কী?", "গতকাল তিথি কী?", "কলকাতার তিথি কী?", "এখন করণ কী?",
])
def test_underspecified_calculation_asks_for_inputs(question, ask):
    response = ask(question)
    assert "YYYY-MM-DD" in response.text and "x-stella-passages" not in response.headers


@pytest.mark.parametrize("question", [
    "What is the Christmas Eve tithi?", "What is the Diwali nakshatra?", "What is the tithi during Christmas?", "What is Diwali tithi?",
    "What is the tithi when Diwali starts?", "What is the New Year tithi?", "What is the Onam tithi?", "Explain the Janmashtami tithi",
    "দুর্গাপুজোর তিথি কী?", "জন্মদিনের তিথি কী?", "বড়দিনের তিথি কী?",
])
def test_a_named_day_asks_for_its_date_instead_of_defining_the_term(question, ask):
    response = ask(question)
    assert "YYYY-MM-DD" in response.text and "x-stella-passages" not in response.headers


@pytest.mark.parametrize("question", [
    "What is the Panjika tithi?", "What is the meaning of the word tithi?", "What is the relationship between karana and tithi?",
    "Explain the idea behind a tithi", "What is the Vedic nakshatra?"])
def test_describing_the_term_is_still_a_definition(question, ask):
    assert "x-stella-passages" in ask(question).headers


def test_definition_does_not_displace_a_chart_request(ask):
    question = "What is a nakshatra? Make a birth chart"
    assert ask(question).text.startswith("For this birth calculation")
    assert "Fixture" in ask(question, profile=PROFILE).text


# Cities outside the presets, and calendar yoga (P2-RAG-002)

@pytest.mark.parametrize("question, heading, zone", [
    ("What is the tithi in Tokyo on 2026-12-03?", "**Tokyo, Japan · 2026-12-03**", "Asia/Tokyo"),
    ("What is the tithi for 2026-12-03 in New York City?", "**New York City, New York, United States · 2026-12-03**", "America/New_York"),
    ("What is the tithi in London on 2026-12-03?", "**London · 2026-12-03**", "Europe/London"),
    # A qualified namesake used to receive the London, England preset.
    ("What is the tithi in London, Ontario on 2026-12-03?", "**London, Ontario, Canada · 2026-12-03**", "America/Toronto"),
    ("What is the yoga in Kolkata on 2026-12-03?", "**Kolkata · 2026-12-03**", "Asia/Kolkata"),
    ("কলকাতার আজকের যোগ কী?", "**Kolkata · ", "Asia/Kolkata"),
    ("What is today's yoga in Kolkata?", "**Kolkata · ", "Asia/Kolkata"),
])
def test_a_named_city_is_calculated_in_its_own_time_zone(question, heading, zone, ask):
    response = ask(question)
    assert response.text.startswith(heading) and f"({zone})" in response.text
    assert response.headers["x-stella-activity"] == "panjika.result.ready"


def test_a_city_result_uses_that_citys_coordinates(ask):
    from datetime import date
    from backend.engine import calculate
    from backend.places import search
    [tokyo] = [p for p in search("Tokyo") if p["exact"]]
    expected = calculate(date(2026, 12, 3), tokyo["lat"], tokyo["lon"], tokyo["zone"])
    text = ask("What is the tithi in Tokyo on 2026-12-03?").text
    assert expected["reference"]["at"] in text and expected["snapshot"]["tithi"] in text


def test_an_ambiguous_city_is_never_guessed(ask):
    response = ask("What is today's tithi in Cambridge?")
    assert "Which place" in response.text and "Massachusetts" in response.text and "England" in response.text
    assert "x-stella-activity" not in response.headers
    assert ask("What is today's tithi in Cambridge, Massachusetts?").text.startswith("**Cambridge, Massachusetts, United States")


@pytest.mark.parametrize("question", [
    "What is the tithi in Tokyo?", "What is the yoga now in Kolkata?",
    "What is today's tithi in London, Atlantis?", "Today's tithi in Kolkata and in Tokyo",
])
def test_incomplete_city_requests_ask_again(question, ask):
    response = ask(question)
    assert "YYYY-MM-DD" in response.text and "x-stella-activity" not in response.headers


@pytest.mark.parametrize("question", [
    "today's tithi in london, ontario", "Today's tithi in London Ontario", "Today's London, Ontario tithi",
    "London (Ontario) tithi today", "Today's New London tithi", "What is today's tithi for new london?",
    "today's tithi in londonderry", "today's tithi in london. ontario", "Kolkata tithi today? Or london ontario", "Today's tithi in Sydney Nova Scotia", "today's tithi in tokyo, not kolkata",
    "Today's tithi in Zzyzxville near Kolkata", "Today's tithi in Tokyo and Paris", "Today's tithi in Tokyo and paris",
    "Today's tithi from London to Paris", "Today's tithi in london in ontario", "today's tithi in tokyo and in kolkata",
    "লন্ডন, অন্টারিওর আজকের তিথি", "লন্ডন অন্টারিও আজকের তিথি কী?", "নিউ লন্ডনের আজকের তিথি", "আজকের তিথি টোকিও, কলকাতা নয়",
])
def test_a_familiar_city_never_stands_in_for_another_place(question, ask):
    assert "YYYY-MM-DD" in daily_reply(question, "en")
    # Chat may ask for something else first, but it must not calculate.
    response = ask(question)
    assert response.text.rstrip().endswith((".", "?", "।")) and "x-stella-activity" not in response.headers


@pytest.mark.parametrize("question, city", [
    ("today's tithi kolkata", "Kolkata"), ("Kolkata's tithi today", "Kolkata"), ("aj kolkatay tithi ki today", "Kolkata"),
    ("Today's tithi in kolkata, india", "Kolkata"), ("Today's tithi in Kolkata West Bengal", "Kolkata"),
    ("Today's tithi in London, UK", "London"), ("Today's tithi in London United Kingdom", "London"),
    ("Give me the Dhaka panjika for today", "Dhaka"), ("What is today's tithi in Kolkata, please?", "Kolkata"),
    ("Today's tithi in Kolkata and what is the nakshatra", "Kolkata"), ("I am in Sydney. Today's tithi?", "Sydney"),
    ("I live in Kolkata. What is today's tithi?", "Kolkata"), ("আজ কলকাতায় কোন তিথি?", "Kolkata"),
    ("Today's tithi and nakshatra in Tokyo, please", "Tokyo, Japan"),
    ("কলকাতার আজকের তিথি কী?", "Kolkata"), ("আজ ঢাকায় তিথি কী?", "Dhaka"), ("আজ লন্ডনে তিথি কী?", "London"),
    ("আজকের সিডনির পঞ্জিকা", "Sydney"), ("কলকাতা, ভারত আজকের তিথি", "Kolkata"),
])
def test_ordinary_city_wording_still_works(question, city, ask):
    assert ask(question).text.startswith(f"**{city} · ")


@pytest.mark.parametrize("place, known", [
    ("in London, Ontario", False), ("london ontario", False), ("New London", False), ("Londonderry", False),
    ("near Kolkata", False), ("Kolkata? Or london ontario?", False), ("লন্ডন অন্টারিও", False),
    ("Kolkata", True), ("in London, England", True), ("at Dhaka", True), ("কলকাতায়", True)])
def test_a_birth_chart_is_not_moved_to_a_familiar_city(place, known, ask):
    for question in (f"Birth chart 1990-01-01 10:00 {place}", f"Birth chart {place} 1990-01-01 10:00"):
        response = ask(question)
        assert ("x-stella-activity" in response.headers) is known
        if not known:
            assert "birthplace" in response.text or "জন্মস্থান" in response.text


@pytest.mark.parametrize("question", [
    # Hindi, English and some country names are also aliases of unrelated towns.
    "What is a tithi in Hindi?", "What is a tithi in English?", "What is a tithi in India?", "What is a tithi in Bangladesh?"])
def test_languages_and_countries_are_not_cities(question, ask):
    assert ask(question).headers["x-stella-passages"] == TITHI


@pytest.mark.parametrize("question", [
    "What is today's yoga class?", "What is the yoga for back pain?", "What is the best yoga studio in Kolkata?"])
def test_exercise_questions_still_reach_ordinary_chat(question, ask):
    assert ask(question).status_code == 503

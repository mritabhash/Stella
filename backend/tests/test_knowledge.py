"""Knowledge library: what may be served, how a question finds it, and what a bad file does."""
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app import TOKEN
from backend.conversation import app
from backend.knowledge import Library
from backend.panjika_glossary import LIBRARY, glossary_reply

CASES = json.loads((Path(__file__).parents[2] / "docs/development/evaluation/retrieval_cases.json").read_text(encoding="utf-8"))

SOURCE = dict(
    id="synthetic", title="Synthetic source", work="Synthetic work", author=None, publisher="Fixture press", published=None,
    language="en", tradition="fixture", region="fixture", url="https://example.test/source", licence="fixture",
    use="reference-only", status="checked", accessed="2026-12-05", characters=["stella", "rhea"], enabled=True)
PASSAGE = dict(
    id="fixture:alpha", concept="alpha", revision=1, source="synthetic", locator="section 1",
    authorship="application-authored summary", checked="2026-12-05", expert_review=None, bengali_review=None,
    enabled=True, aliases=["alphaword"], en="Alpha in English.", bn="আলফা।")


def collection(*passages, **changes):
    return dict(collection="fixture", version=1, characters=["stella"], context=["fixturecontext"],
                passages=list(passages)) | changes


@pytest.fixture
def load(tmp_path):
    def build(*collections, sources=(SOURCE,)):
        (tmp_path / "sources.json").write_text(json.dumps(list(sources)), encoding="utf-8")
        for number, item in enumerate(collections):
            text = item if isinstance(item, str) else json.dumps(item)
            (tmp_path / f"{number}.json").write_text(text, encoding="utf-8")
        return Library(tmp_path)
    return build


def found(library, question, character="stella"):
    return [p.concept for p in library.retrieve(question, character)]


# What may be served

def test_a_permitted_passage_is_served_with_its_source(load):
    library = load(collection(PASSAGE))
    [passage] = library.retrieve("alphaword", "stella")
    assert passage is library.resolve("fixture:alpha", "stella")
    assert (passage.source_title, passage.source_url) == ("Synthetic source", "https://example.test/source")
    assert library.versions == {"fixture": 1} and not library.errors


@pytest.mark.parametrize("source, passage", [
    ({"enabled": False}, {}), ({"status": "candidate"}, {}), ({"use": "restricted"}, {}),
    ({}, {"enabled": False}), ({}, {"checked": None}),
])
def test_withdrawn_or_unchecked_records_are_not_served(load, source, passage):
    library = load(collection(PASSAGE | passage), sources=[SOURCE | source])
    assert library.resolve("fixture:alpha", "stella") is None and found(library, "alphaword") == []
    assert not library.errors


@pytest.mark.parametrize("by_source, by_collection, allowed", [
    (["stella"], ["stella", "rhea"], {"stella"}), (["stella", "rhea"], ["rhea"], {"rhea"}), (["rhea"], ["stella"], set())])
def test_a_character_needs_permission_from_the_source_and_the_collection(load, by_source, by_collection, allowed):
    library = load(collection(PASSAGE, characters=by_collection), sources=[SOURCE | {"characters": by_source}])
    for character in ("stella", "rhea", "unknown", "", None):
        expected = character in allowed
        assert bool(library.resolve("fixture:alpha", character)) is expected
        assert bool(library.retrieve("alphaword", character)) is expected


def test_a_hidden_passage_does_not_affect_what_another_character_retrieves(load):
    general = PASSAGE | {"general": True}
    specific = PASSAGE | {"id": "private:beta", "concept": "beta", "aliases": ["alphaword betaword"]}
    library = load(collection(general), collection(specific, collection="private", characters=["rhea"]))
    assert found(library, "alphaword betaword") == ["alpha"]


@pytest.mark.parametrize("use, served", [("reference-only", False), ("public-domain", True), ("licensed", True)])
def test_a_quotation_needs_permission_to_reproduce_it(load, use, served):
    library = load(collection(PASSAGE | {"authorship": "quotation"}), sources=[SOURCE | {"use": use}])
    assert bool(library.passages) is served and bool(library.errors) is not served


# A bad file

@pytest.mark.parametrize("bad", [
    "not json",
    collection(PASSAGE, PASSAGE | {"aliases": ["otherword"]}, collection="fixture"),
    collection(PASSAGE, PASSAGE | {"id": "fixture:beta"}),
    collection(PASSAGE | {"aliases": ["?!"]}),
    collection(PASSAGE | {"id": "elsewhere:alpha"}),
    collection(PASSAGE | {"source": "missing"}),
    collection(PASSAGE | {"unexpected": 1}),
    collection(PASSAGE | {"en": ""}),
], ids=["syntax", "duplicate id", "duplicate alias", "empty alias", "foreign id", "unknown source", "unknown field", "no text"])
def test_a_bad_collection_is_left_out_whole_and_the_others_still_work(load, bad):
    good = PASSAGE | {"id": "good:gamma", "concept": "gamma", "aliases": ["gammaword"]}
    library = load(bad, collection(good, collection="good"))
    assert list(library.passages) == ["good:gamma"] and list(library.errors) == ["0.json"]
    assert library.versions == {"good": 1}


def test_a_second_collection_cannot_replace_the_first(load):
    library = load(collection(PASSAGE), collection(PASSAGE | {"en": "Replaced."}, version=2))
    assert library.passages["fixture:alpha"].en == "Alpha in English."
    assert library.versions == {"fixture": 1} and list(library.errors) == ["1.json"]


# How a question finds a passage

def test_the_more_specific_passage_wins(load):
    beta = PASSAGE | {"id": "fixture:beta", "concept": "beta", "aliases": ["fixed alphaword"]}
    library = load(collection(PASSAGE, beta))
    assert found(library, "alphaword") == ["alpha"]
    assert found(library, "the fixed alphawords") == ["beta"]


def test_an_ambiguous_word_needs_context_or_a_certain_match(load):
    beta = PASSAGE | {"id": "fixture:beta", "concept": "beta", "aliases": ["betaword"], "ambiguous": True}
    library = load(collection(PASSAGE, beta))
    assert found(library, "betaword") == []
    assert found(library, "fixturecontext betaword") == ["beta"]
    assert found(library, "alphaword and betaword") == ["alpha", "beta"]


def test_a_general_passage_is_only_a_fallback(load):
    beta = PASSAGE | {"id": "fixture:beta", "concept": "beta", "aliases": ["betaword"], "general": True}
    library = load(collection(PASSAGE, beta))
    assert found(library, "betaword") == ["beta"]
    assert found(library, "betaword alphaword") == ["alpha"]


def test_an_exclusion_is_matched_as_spelled(load):
    library = load(collection(PASSAGE | {"aliases": ["koron"], "excludes": ["koran"]}))
    assert found(library, "koron") == ["alpha"] and found(library, "korona") == []
    assert found(library, "koran") == []


# The shipped collection

def test_the_shipped_library_loads_without_errors():
    assert LIBRARY.errors == {} and LIBRARY.versions == {"panjika-glossary": 3}


def test_no_shipped_passage_reaches_another_character():
    for character in ("rhea", "unknown", "", None):
        for passage in LIBRARY.passages.values():
            assert LIBRARY.resolve(passage.id, character) is None
            for alias in passage.aliases:
                assert LIBRARY.retrieve(f"panjika {alias}", character) == []


@pytest.mark.parametrize("question, expected", CASES["development"])
def test_development_questions(question, expected):
    reply = glossary_reply(question, "en", "stella")
    assert [p.id.split(":")[1] for p in (reply[1] if reply else [])] == expected


def test_location_and_time_zone_qualifiers_are_stated():
    # Corrections from Astra's passage audit, in both languages.
    for concept, en, bn in (("day-from-sunrise", "Central Station", "কেন্দ্রীয় স্থান"), ("moon-age", "Central Station", "কেন্দ্রীয় স্থান"),
                            ("ahargana", "Indian Standard Time", "ভারতীয় প্রমাণ সময়")):
        passage = LIBRARY.passages["panjika-glossary:" + concept]
        assert en in passage.en and bn in passage.bn and passage.revision == 2


def test_a_new_concept_is_answered_by_the_endpoint_without_a_model(monkeypatch):
    async def unavailable(self, request, **kwargs):
        raise httpx.ConnectError("model disabled in tests")
    monkeypatch.setattr(httpx.AsyncClient, "send", unavailable)

    def ask(character):
        return TestClient(app).post(
            f"/api/characters/{character}/chat", headers={"x-stella-token": TOKEN},
            json={"messages": [{"role": "user", "content": "অয়নাংশ কী?"}], "language": "bn-IN"})
    passage = LIBRARY.passages["panjika-glossary:ayanamsa"]
    response = ask("stella")
    assert response.headers["x-stella-passages"] == passage.id
    assert response.text == f"{passage.bn}\n\n[{passage.source_title}]({passage.source_url})"
    assert ask("rhea").status_code == 403

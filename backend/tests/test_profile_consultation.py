import base64
import json
from fastapi.testclient import TestClient
from backend.app import TOKEN
from backend.conversation import app

client = TestClient(app)
profile = dict(id="fixture", name="Fixture", date="1999-12-02", time="18:15", place="Kolkata")


def ask(question, state=None, person=profile, character="stella"):
    response = client.post(f"/api/characters/{character}/chat", json={
        "messages":[{"role":"user","content":question}], "profile":person, "consultation":state
    }, headers={"x-stella-token":TOKEN})
    header = response.headers.get("x-stella-consultation")
    return response, json.loads(base64.urlsafe_b64decode(header)) if header else None


def test_profile_followups_and_private_correction():
    response,state = ask("What Dasha am I in?")
    assert response.status_code == 200 and "Fixture" in response.text
    response,state = ask("When does it change?",state)
    assert "Next Antardasha boundary" in response.text
    response,state = ask("What about next year?",state)
    assert str(state["focus_year"]) in response.text
    response,state = ask("Actually, I was born at 6:40 PM, not 6:15.",state)
    assert state["birth_time_override"] == "18:40:00"
    assert "18:15 → 18:40" in response.text and "Before correction" in response.text
    response,state = ask("আমার দশা কী?",state)
    assert "মহাদশা" in response.text and "18:40" in response.text
    response,state = ask("What Dasha am I in?", state, {**profile, "id":"another"})
    assert "18:15" in response.text and state["birth_time_override"] is None


def test_ambiguous_profiles_and_character_scope():
    response,state = ask("Compare my dasha with hers")
    assert "Which person" in response.text and state is None
    response,_ = ask("Dasha?",character="rhea")
    assert response.status_code == 403


def test_compound_request_does_not_invent_second_profile_or_timing():
    response,state = ask("Compare our charts and find a suitable wedding date.")
    assert "Muhurta rules" in response.text and state is None


def test_unrelated_correction_keeps_previous_clock():
    _,state = ask("What Dasha am I in?")
    response,updated = ask("Actually my birthplace is Dhaka",state)
    assert "birthplace" in response.text and updated == state

def ask_pair(question, state=None):
    return client.post("/api/characters/stella/chat",json={
        "messages":[{"role":"user","content":question}],"consultation":state,
        "profile":profile,"comparison_profile":{**profile,"id":"other","name":"Mira","place":"London"}
    }, headers={"x-stella-token":TOKEN})


def test_authorised_pair_only_used_on_request():
    pair=ask_pair("Compare our charts and find a wedding date.")
    assert pair.status_code==200 and pair.text.count("Ascendant")==2
    assert "Fixture · Kolkata" in pair.text and "Mira · London" in pair.text
    assert "Muhurta rules" in pair.text
    mine=ask_pair("What is my dasha?")
    assert "Fixture" in mine.text and "Mira" not in mine.text
    missing=ask_pair("What is Sam's dasha?")
    assert "Which person" in missing.text and "Mahadasha" not in missing.text
    named=ask_pair("What is Mira's dasha?")
    assert "Mira · London" in named.text and "Fixture" not in named.text
    state=json.loads(base64.urlsafe_b64decode(named.headers["x-stella-consultation"]))
    follow=ask_pair("When does it change?",state)
    assert "Mira · London" in follow.text and "Next Antardasha boundary" in follow.text


def test_uncertain_birth_times_do_not_produce_precise_charts():
    for precision in ("approximate","unknown","range"):
        response,_=ask("What is my dasha?",person={**profile,"time_precision":precision})
        assert "recorded local birth time" in response.text and "Mahadasha" not in response.text


def test_place_search_identifies_namesakes_and_bengali_alias():
    from backend.places import search,resolve
    matches=search("Cambridge")
    assert len({p["country"] for p in matches if p["name"]=="Cambridge"})>1
    assert all(p["cc"]=="US" for p in search("Cambridge, US"))
    kolkata=next(p for p in search("কলকাতা") if p["name"]=="Kolkata")
    assert resolve(kolkata["id"])[-1]=="Asia/Kolkata"


def test_relationship_requires_an_explicitly_labelled_profile():
    unlabelled=ask_pair("Compare my chart with my mother's.")
    assert "Which profile" in unlabelled.text and "Ascendant" not in unlabelled.text
    response=client.post("/api/characters/stella/chat", json={
        "messages":[{"role":"user","content":"What is my mother's dasha?"}],
        "profile":profile,"comparison_profile":{**profile,"id":"m","name":"Mother","relationship":"mother"}
    },headers={"x-stella-token":TOKEN})
    assert "Mother · Kolkata" in response.text and "Fixture" not in response.text

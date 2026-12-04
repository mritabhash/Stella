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

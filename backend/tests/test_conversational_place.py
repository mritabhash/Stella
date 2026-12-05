from fastapi.testclient import TestClient
from backend.app import TOKEN
from backend.conversation import app


def ask(*texts):
    turns=[{"role": "assistant" if i%2 else "user","content":text} for i,text in enumerate(texts)]
    response=TestClient(app).post("/api/characters/stella/chat",headers={"x-stella-token":TOKEN},json={"messages":turns})
    assert response.status_code==200
    return response.text


def test_place_search_results_carry_the_geonames_credit():
    response=TestClient(app).get("/api/characters/stella/places?q=Kolkata",headers={"x-stella-token":TOKEN})
    body=response.json()
    assert response.status_code==200 and body["places"]
    credit=body["attribution"]
    assert credit["name"]=="GeoNames" and credit["url"]=="https://www.geonames.org/"
    assert credit["licence"]=={"name":"CC BY 4.0","url":"https://creativecommons.org/licenses/by/4.0/"}
    assert credit["changes"] and credit["warranty"] and "GeoNames" in credit["text"] and "CC BY 4.0" in credit["text"]


def test_explicit_birthplace_uses_geonames():
    assert "Ascendant" in ask("Birth chart, born in Tokyo, Japan on 1999-12-02 at 14:30")


def test_namesake_requires_clarification_before_calculation():
    first="Birth chart: 1999-12-02 14:30, birthplace: Cambridge"
    question=ask(first)
    assert "birthplace" in question and "Ascendant" not in question
    assert "Ascendant" in ask(first,question,"Cambridge, Massachusetts, US")


def test_unsupported_qualifier_never_falls_back_to_london_preset():
    answer=ask("Birth chart 1999-12-02 14:30, birthplace: London, Atlantis")
    assert "birthplace" in answer and "Ascendant" not in answer

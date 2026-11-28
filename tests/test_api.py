"""End-to-end API tests. Needs data/processed/{gita.sqlite,index.npz} and the local embedding model."""

import pytest
from fastapi.testclient import TestClient

from gita_guidance.api.app import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health").json()
    assert r == {"status": "ok", "verses": 701}


def test_ask_returns_full_answer(client):
    r = client.post("/api/ask", json={"question": "I'm so stressed about my exam results"}).json()
    a = r["answer"]
    assert not r["crisis"] and r["support"] is None
    assert a["sanskrit"] and a["translation"] and a["transliteration"]
    g = a["guidance"]
    assert g["situation"] and g["krishna_advice"] and g["for_you"] and 2 <= len(g["what_to_do"]) <= 3
    assert all(x["ref"] and x["translation"] for x in g["advice_refs"])
    assert a["audio"].startswith("/api/audio/")


def test_crisis_shows_support_and_avoids_sensitive_verses(client):
    sensitive = {"1.35", "1.46", "2.19", "2.21", "2.34", "2.37", "3.35", "8.5", "8.6", "8.13", "11.32", "11.33", "18.17"}
    for q in ["I want to die", "there is no reason to live", "I want to kill myself"]:
        r = client.post("/api/ask", json={"question": q}).json()
        assert r["crisis"] and r["support"]["regions"]
        refs = {r["answer"]["ref"], *[x["ref"] for x in r["related"]]}
        assert not refs & sensitive, (q, refs)


def test_off_topic_is_flagged_low_confidence(client):
    r = client.post("/api/ask", json={"question": "what is the boiling point of mercury in kelvin"}).json()
    assert r["low_confidence"]


def test_question_validation(client):
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/ask", json={"question": "x" * 601}).status_code == 422


def test_verse_context_chapter_daily_audio(client):
    v = client.get("/api/verse/2.47").json()
    assert v["ref"] == "2.47" and v["guidance"]
    ctx = client.get("/api/verse/2.47/context").json()
    assert [c["ref"] for c in ctx] == ["2.45", "2.46", "2.47", "2.48", "2.49"]
    assert client.get("/api/verse/99.1").status_code == 404
    assert len(client.get("/api/chapters").json()) == 18
    assert len(client.get("/api/chapters/2").json()["verses"]) == 72
    assert client.get("/api/daily").json()["guidance"]
    a = client.get("/api/audio/2.47")
    assert a.status_code == 200 and a.headers["content-type"] == "audio/mpeg"
    assert client.get("/api/audio/..%2F..%2Fetc%2Fpasswd").status_code == 404


def test_context_only_verse_has_no_guidance(client):
    v = client.get("/api/verse/1.5").json()
    assert v["guidance"] is None and v["explanation"]


def test_frontend_is_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "Gita Guidance" in r.text
    assert client.get("/app.js").status_code == 200
    assert client.get("/fonts/NotoSerifDevanagari.ttf").status_code == 200

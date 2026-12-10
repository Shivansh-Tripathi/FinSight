from fastapi.testclient import TestClient
from app import main

client = TestClient(main.app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_rejects_non_pdf():
    r = client.post("/documents", files={"file": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 400


def test_ask_validates_question():
    assert client.post("/ask", json={"question": "a"}).status_code == 422


def test_ask_fallback_when_nothing_retrieved(monkeypatch):
    from app import rag
    monkeypatch.setattr(rag, "retrieve", lambda q, d=None: [])
    r = client.post("/ask", json={"question": "What is the CEO's favourite colour?"})
    assert r.json()["sources"] == []
    assert "couldn't find" in r.json()["answer"]

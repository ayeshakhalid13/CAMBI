"""Smoke tests for API endpoints."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_hello():
    r = client.get("/hello")
    assert r.status_code == 200
    assert "message" in r.json()


def test_greet():
    r = client.get("/greet/Alice")
    assert r.status_code == 200
    assert "Alice" in r.json()["message"]

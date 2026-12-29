from statement import statement
from test_day2 import demo as demo
from test_day2 import prepare


def test_privacy(client):
    assert (
        client.post(
            "/api/demo", headers={"Origin": "https://untrusted.invalid"}
        ).status_code
        == 403
    )
    r = client.post("/api/demo", headers={"Origin": "http://localhost:3000"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "httponly" in r.headers["set-cookie"].lower()
    assert "samesite=strict" in r.headers["set-cookie"].lower()
    r = client.post(
        "/api/agent", json={"question": "My UPI PIN is private", "month": "2026-11"}
    )
    assert r.status_code == 422 and "private" not in r.text
    r = client.post(
        "/api/login", json={"email": "example@localhost", "password": "sensitive"}
    )
    assert r.status_code == 422 and "sensitive" not in r.text
    assert (
        client.post("/api/speech?language=Auto", content=b"x" * 1100000).status_code
        == 413
    )


def test_limits(client):
    for _ in range(10):
        assert client.post("/api/login", json={}).status_code == 422
    r = client.post("/api/login", json={})
    assert r.status_code == 429 and "retry-after" in r.headers


def test_delete(demo):
    c = demo
    r = c.post(
        "/api/documents",
        params={"kind": "Bank statement"},
        files={"file": ("test.pdf", statement(), "application/pdf")},
    )
    assert r.status_code == 422 and c.get("/api/documents").json() == []
    path, rows = prepare(c)
    c.post(path + "/confirm", json={"rows": rows[:1]}).raise_for_status()
    c.delete(path).raise_for_status()
    assert c.get(path).status_code == 404
    entries = c.get("/api/transactions?month=2026-12").json()
    assert len(entries) == 1 and entries[0]["document_id"] is None
    path, _ = prepare(c)
    c.post("/api/demo")
    assert c.delete(path).status_code == 404

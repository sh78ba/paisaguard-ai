import json
import os
import subprocess
import sys

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sarvamai import SarvamAI
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

os.environ["DATABASE_URL"] = "sqlite://"
import assistant
import finance
from main import app, database


@pytest.fixture
def client(tmp_path):
    url = f"sqlite:///{tmp_path}/test.db"
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env={**os.environ, "DATABASE_URL": url},
        check=True,
    )
    engine = create_engine(url)

    def temp_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[database] = temp_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()


def test_demo(client, monkeypatch):
    assert client.get("/api/ready").status_code == 200
    assert client.get("/api/dashboard").status_code == 401
    client.post("/api/demo").raise_for_status()
    d = client.get("/api/dashboard").json()
    assert d["summary"] == {
        "month": "2026-11",
        "income": 4500000,
        "expenses": 3250000,
        "surplus": 1250000,
        "rate": "27.78",
        "balance": 3750000,
        "spending": {
            "Rent": 1200000,
            "Loan EMI": 800000,
            "Food & delivery": 650000,
            "Shopping": 350000,
            "Transport": 150000,
            "Subscriptions": 100000,
        },
    }
    assert [t["net"] for t in d["trends"]] == [1250000] * 3
    assert len(client.get("/api/transactions").json()) == 75
    monkeypatch.setattr(assistant, "ask", lambda q, s: str(s["balance"]))
    assert (
        client.post(
            "/api/chat", json={"month": "2026-09", "question": "Balance?"}
        ).json()["answer"]
        == "1250000"
    )


def test_auth_crud(client):
    creds = {"email": "a@example.org", "password": "example-long-password"}
    client.post("/api/register", json=creds).raise_for_status()
    client.post("/api/logout").raise_for_status()
    assert client.get("/api/transactions").status_code == 401
    assert (
        client.post("/api/login", json={**creds, "password": "incorrect!"}).status_code
        == 401
    )
    client.post("/api/login", json=creds).raise_for_status()
    d = client.get("/api/dashboard").json()
    body = dict(
        date="2026-10-03",
        merchant="Cafe",
        amount=12001,
        kind="expense",
        account_id=d["accounts"][0]["id"],
        category_id=d["categories"][2]["id"],
    )
    row = client.post("/api/transactions", json=body).json()
    url = f"/api/transactions/{row['id']}"
    assert client.put(url, json={**body, "amount": 22001}).json()["amount"] == 22001
    assert client.get("/api/dashboard").json()["summary"]["balance"] == -22001
    client.post("/api/demo").raise_for_status()
    assert client.delete(url).status_code == 404
    assert client.put(url, json=body).status_code == 404
    assert client.post("/api/transactions", json=body).status_code == 404
    client.post("/api/login", json=creds).raise_for_status()
    client.delete(url).raise_for_status()
    assert client.get("/api/transactions").json() == []


def test_math():
    from types import SimpleNamespace

    def entry(kind, amount):
        return SimpleNamespace(kind=kind, amount=amount, category_id=1)

    rows = [
        entry("expense", 900),
        entry("refund", 10),
        entry("transfer", 30),
        entry("repayment", 900),
    ]
    assert finance.total_expenses(rows) == 890
    assert finance.savings_rate(rows) is None
    assert finance.savings_rate(rows + [entry("income", 800)]) == "-11.25"


@pytest.mark.parametrize(
    "mode,status", [("ok", 200), ("invalid", 502), ("busy", 429), ("timeout", 504)]
)
def test_sdk(mode, status):
    def handler(req):
        assert json.loads(req.content)["model"] == "sarvam-105b"
        if mode == "timeout":
            raise httpx.ReadTimeout("timeout")
        if mode == "busy":
            return httpx.Response(429, json={"message": "busy"})
        call = {
            "id": "1",
            "type": "function",
            "function": {
                "name": "financial_summary",
                "arguments": json.dumps(
                    {"fields": ["income" if mode == "ok" else "fake"]}
                ),
            },
        }
        return httpx.Response(
            200,
            json={
                "id": "test",
                "object": "chat.completion",
                "created": 1,
                "model": "sarvam-105b",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [call],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "usage": {
                    "completion_tokens": 10,
                    "prompt_tokens": 10,
                    "total_tokens": 20,
                },
            },
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as transport:
        sdk = SarvamAI(api_subscription_key="test", httpx_client=transport)
        try:
            answer = assistant.ask(
                "income?", {"month": "2026-11", "income": 4500000}, sdk
            )
        except HTTPException as exc:
            assert exc.status_code == status and status != 200
        else:
            assert status == 200 and "45,000.00" in answer

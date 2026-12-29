import base64
from types import SimpleNamespace as NS

import pytest
from fastapi import HTTPException

import insights
import playback
from test_day2 import demo as demo
from test_day2 import prepare, upload
from test_day3 import MONTH, QUESTION, SUMMARY, audio, stub


def test_score():
    def score(**changes):
        return insights.health({**SUMMARY, **changes}, [], {"items": []})["score"]

    assert score() == 71
    assert score(income=0) is None
    assert score(spending={}) is None
    assert score(balance=-1, surplus=-1, spending={"Loan EMI": 3000000}) == 0
    assert score(spending={"Rent": 100}) == 100
    goal = NS(kind="Phone", allocated=3750000, target=6000000, monthly=2000000)
    result = insights.health(SUMMARY, [goal], {"items": []})
    assert result["score"] == 56 and len(result["ideas"]) == 2


def test_rank(monkeypatch):
    fn = NS(name="prioritize", arguments='{"index":1}')
    choice = NS(message=NS(tool_calls=[NS(function=fn)]))

    def call(**kw):
        assert "private" not in str(kw)
        return NS(choices=[choice])

    monkeypatch.setattr(
        insights, "SarvamAI", lambda **kw: NS(chat=NS(completions_v2=call))
    )
    monkeypatch.setattr(
        insights,
        "settings",
        NS(sarvam_api_key=NS(get_secret_value=lambda: None), sarvam_timeout=1),
    )
    ideas = [
        dict(page=4, title="private"),
        dict(page=6, title="Build your cash buffer"),
    ]
    assert insights.prioritize(ideas) == 1
    for bad in ['{"index":true}', '{"index":2}', "bad"]:
        fn.arguments = bad
        assert insights.prioritize(ideas) is None


def test_link_or_keep(demo):
    path, rows = prepare(demo)
    demo.post(path + "/confirm", json={"rows": [rows[12], rows[2]]}).raise_for_status()
    doc = upload(demo, b"\n")
    path = f"/api/documents/{doc['id']}/confirm"
    card = dict(
        rows[12],
        direction="credit",
        merchant="Payment received thank you",
        reference="OTHER",
    )

    def submit(**kw):
        return demo.post(
            path,
            json={
                "rows": [rows[1], dict(rows[2], match_id="separate"), dict(card, **kw)]
            },
        )

    r = submit()
    assert r.status_code == 409
    candidate = r.json()["detail"]["matches"]["12"][0]
    assert "card payment" in candidate["reason"]
    assert submit(match_id=99999).status_code == 409
    assert submit(match_id=True).status_code == 422
    assert submit(match_id=candidate["id"], destination_id=None).status_code == 422
    assert len(demo.get("/api/transactions").json()) == 77
    done = submit(match_id=candidate["id"]).raise_for_status().json()
    assert done["linked"] == 1 and len(done["imported"]) == 2
    assert submit().json() == done
    assert len(demo.get("/api/transactions").json()) == 79


def test_match_isolation(demo):
    path, rows = prepare(demo)
    demo.post(path + "/confirm", json={"rows": rows[:1]}).raise_for_status()
    demo.post("/api/demo").raise_for_status()
    path, rows = prepare(demo)
    demo.post(path + "/confirm", json={"rows": rows[:1]}).raise_for_status()


def test_speech():
    turn = NS(answer="Demo", results=[dict(tool="get_financial_summary", data=SUMMARY)])
    result = NS(audios=[base64.b64encode(audio())])
    calls = []

    def convert(**kw):
        calls.append(kw)
        return result

    sdk = NS(text_to_speech=NS(convert=convert))
    assert playback.audio(turn, "Hindi", sdk) == audio()
    assert "आय" in calls[0]["text"] and calls[0]["language_code"] == "hi-IN"
    result.audios = ["broken"]
    with pytest.raises(HTTPException) as err:
        playback.audio(turn, "English", sdk)
    assert err.value.status_code == 502 and calls[1]["text"] == "Demo"


def test_playback_owner(client, monkeypatch):
    url = "/api/playback?language=English&key="
    assert client.post(url + "1").status_code == 401
    client.post("/api/demo").raise_for_status()
    stub(
        monkeypatch,
        [
            ("simulate_purchase", '{"amount_rupees":25000,"product":"phone"}'),
            ("explain", '{"focus":"budget"}'),
        ],
    )
    stream = client.post("/api/agent", json=QUESTION)
    assert "saved" in stream.text
    url += str(client.get("/api/history?month=" + MONTH).json()[0]["id"])
    monkeypatch.setattr(playback, "audio", lambda *args: audio())
    assert client.post(url).content == audio()
    client.post("/api/demo").raise_for_status()
    assert client.post(url).status_code == 404


@pytest.mark.parametrize(
    "kind,expected",
    [("Credit card statement", "repayment"), ("Bank statement", "income")],
)
def test_payment_received(demo, monkeypatch, kind, expected):
    import extraction
    from test_day2 import statement

    async def extract(*args):
        return "fixture", {
            "transactions": [
                dict(
                    merchant="Payment received via NEFT",
                    date="2026-12-18",
                    amount="3500",
                    currency="INR",
                    reference="ABC",
                    direction="credit",
                )
            ]
        }

    monkeypatch.setattr(extraction, "extract", extract)
    doc = (
        demo.post(
            "/api/documents",
            params={"kind": kind},
            data={"consent": "true"},
            files={"file": ("demo.pdf", statement(), "application/pdf")},
        )
        .raise_for_status()
        .json()
    )
    draft = demo.get(f"/api/documents/{doc['id']}").json()["rows"][0]
    assert draft["kind"] == expected

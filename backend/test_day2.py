import asyncio
from io import BytesIO

import httpx
import pytest
from PIL import Image

import documents
import extraction
import merchants
from statement import ROWS, statement


@pytest.mark.parametrize("ext,fmt", [("jpg", "JPEG"), ("png", "PNG"), ("tiff", "TIFF")])
def test_image(ext, fmt):
    buf = BytesIO()
    Image.new("RGB", (8, 8)).save(buf, format=fmt)
    extraction.validate_file("x." + ext, "image/" + fmt.lower(), buf.getvalue())
    with pytest.raises(ValueError):
        extraction.validate_file("x.pdf", "application/pdf", buf.getvalue())


def test_validation():
    extraction.validate_file("demo.pdf", "application/pdf", statement())
    for name, data in [
        ("x.pdf", b"%PDF-bogus"),
        ("x.exe", statement()),
        ("x.pdf", b"x" * (extraction.LIMIT + 1)),
    ]:
        with pytest.raises(ValueError):
            extraction.validate_file(name, "application/pdf", data)


def test_parse():
    with pytest.raises(ValueError):
        documents.parse({"transactions": []})
    r = documents.parse(
        {
            "transactions": [
                dict(
                    amount="₹ 1,20,040.20",
                    date="2026-02-29",
                    direction="?",
                    currency="usd",
                )
            ]
        }
    )[0]
    assert (
        r["amount"] == "120040.20"
        and r["date"] == r["direction"] == ""
        and r["currency"] == "USD"
    )
    for value in ["1.234", "0", "-2", "4,5", "nan", None]:
        assert documents.amount_text(value) == ""
    assert merchants.category("UPI / Myntra") == "Shopping"
    assert merchants.kind_for("Myntra reversal", "credit") == "refund"
    assert merchants.kind_for("Card payment", "debit") == "repayment"
    assert merchants.kind_for("Reserve transfer", "credit") == "transfer"


def test_retry(monkeypatch):
    attempts = []

    async def operation():
        attempts.append(1)
        if len(attempts) < 3:
            raise httpx.ReadTimeout("timeout")
        return "ok"

    async def skip(_):
        pass

    monkeypatch.setattr(asyncio, "sleep", skip)
    assert asyncio.run(extraction.retry(operation)) == "ok" and len(attempts) == 3


@pytest.fixture
def demo(client, monkeypatch):
    async def extract(*args):
        return "fixture", {
            "transactions": [
                dict(
                    merchant=m,
                    date=f"2026-12-{day:02}",
                    amount=str(abs(a)),
                    currency="INR",
                    reference=f"PG26{1001 + i}",
                    direction="credit" if a > 0 else "debit",
                )
                for i, (day, m, a) in enumerate(ROWS)
            ]
        }

    async def suggest(names):
        return {n: "Shopping" for n in names}

    monkeypatch.setattr(extraction, "extract", extract)
    monkeypatch.setattr(merchants, "suggest", suggest)
    client.post("/api/demo").raise_for_status()
    return client


def upload(c, extra=b""):
    return (
        c.post(
            "/api/documents",
            params={"kind": "Bank statement"},
            data={"consent": "true"},
            files={"file": ("demo.pdf", statement() + extra, "application/pdf")},
        )
        .raise_for_status()
        .json()
    )


def prepare(c):
    job = upload(c)
    path = "/api/documents/" + str(job["id"])
    review = c.get(path).json()
    assert review["state"] == "Needs Review"
    accounts = c.get("/api/dashboard").json()["accounts"]
    rows = []
    for draft in review["rows"]:
        row = {k: v for k, v in draft.items() if k not in ("original", "basis")}
        row.update(
            verified=True,
            account_id=accounts[0]["id"],
            amount=abs(ROWS[row["index"]][2]) * 100,
        )
        if row["kind"] in ("repayment", "transfer"):
            row["destination_id"] = accounts[1 if row["kind"] == "repayment" else 2][
                "id"
            ]
        rows.append(row)
    return path, rows


def test_import_and_scenarios(demo):
    c = demo
    path, rows = prepare(c)
    assert upload(c)["duplicate"]
    assert len(c.get("/api/transactions").json()) == 75

    def submit(entries):
        return c.post(path + "/confirm", json={"rows": entries})

    for bad in [
        dict(verified=False),
        dict(currency="USD"),
        dict(amount=0),
        dict(direction="debit"),
        dict(index=99),
    ]:
        assert submit([rows[1], {**rows[0], **bad}]).status_code == 422
    assert submit(rows[:1] * 2).status_code == 422
    assert len(c.get("/api/transactions").json()) == 75
    first = submit(rows).raise_for_status().json()
    assert first["state"] == "Completed" and submit(rows).json() == first
    tx = c.get("/api/transactions?month=2026-12").json()
    assert len(tx) == 19 and all(
        t["document_id"] == first["id"] and t["reference"] for t in tx
    )
    d = c.get("/api/dashboard").json()
    assert d["summary"]["income"] == 4500000
    assert d["summary"]["expenses"] == sum(
        -a * 100 for i, (_, _, a) in enumerate(ROWS) if i not in (0, 12, 13)
    )
    report = d["leaks"]
    items = report["items"]
    assert all(
        o["evidence"] and o["assumptions"] and o["status"] == "Pending" for o in items
    )
    assert {o["type"] for o in items} == {
        "spike",
        "discretionary",
        "duplicate",
        "late_fee",
        "bank_charge",
        "increase",
        "delivery",
        "subscription",
    }
    assert (
        sum(o["monthly"] for o in items if o["type"] in ("increase", "subscription"))
        == 91800
    )
    assert (
        sum(o["monthly"] for o in items if o["type"] in ("discretionary", "spike"))
        == 365000
    )
    assert report["monthly"] == (918 + 3650 + 425 + 75 + 450 + 477) * 100
    assert report["annual"] == report["monthly"] + 11 * (918 + 2650 + 477) * 100
    key = "/api/leaks/" + items[0]["id"]
    for state in ("Accepted", "Dismissed"):
        c.put(key, json=dict(month="2026-12", status=state)).raise_for_status()
        updated = c.get("/api/dashboard").json()["leaks"]
        assert updated["items"][0]["status"] == state
        assert updated["monthly"] == report["monthly"] - (
            items[0]["monthly"] if state == "Dismissed" else 0
        )
    c.post("/api/demo").raise_for_status()
    assert c.put(key, json=dict(month="2026-12", status="Accepted")).status_code == 404


def test_review_isolation_and_correction(demo):
    c = demo
    path, rows = prepare(c)
    row = rows[2]
    row["category_id"] = c.get("/api/dashboard").json()["categories"][8]["id"]
    data = {"rows": [row]}
    assert len(c.post(path + "/confirm", json=data).json()["imported"]) == 1
    another = upload(c, b"\n")
    draft = c.get("/api/documents/" + str(another["id"])).json()["rows"][2]
    assert draft["basis"] == "Your rule" and draft["category_id"] == row["category_id"]
    c.post("/api/demo").raise_for_status()
    assert c.get("/api/documents").json() == []
    assert c.get(path).status_code == 404
    assert c.post(path + "/confirm", json=data).status_code == 404
    new, own = prepare(c)
    assert new != path and own[2]["category_id"] != row["category_id"]
    assert c.post(new + "/confirm", json=data).status_code == 404
    c.post("/api/logout")
    assert c.get(new).status_code == 401


def test_failed_retry(demo, monkeypatch):
    async def timeout(*args):
        raise TimeoutError

    with monkeypatch.context() as context:
        context.setattr(extraction, "extract", timeout)
        job = upload(demo)
        assert demo.get("/api/documents").json()[0]["state"] == "Failed"
    path, _ = prepare(demo)
    assert path.endswith("/" + str(job["id"]))


def test_interrupted_job(demo, monkeypatch):
    from datetime import timedelta

    now = documents.clock()
    with monkeypatch.context() as context:
        context.setattr(documents, "process", lambda *args: None)
        job = upload(demo)
    assert job["state"] == "Uploaded"
    monkeypatch.setattr(documents, "clock", lambda: now + timedelta(minutes=4))
    assert demo.get("/api/documents").json()[0]["state"] == "Failed"
    assert upload(demo)["id"] == job["id"]
    assert demo.get("/api/documents").json()[0]["state"] == "Needs Review"


def test_recurring_requires_prior_charge_and_caps_refunds(demo):
    c = demo

    def report(month):
        return c.get("/api/dashboard", params={"month": month}).json()["leaks"]["items"]

    assert not any(o["type"] == "subscription" for o in report("2026-09"))
    assert len([o for o in report("2026-10") if o["type"] == "subscription"]) == 3
    d = c.get("/api/dashboard").json()
    category = next(t["id"] for t in d["categories"] if t["name"] == "Subscriptions")
    for date, amount, kind in [
        ("2026-12-06", 90000, "expense"),
        ("2026-12-08", 90000, "refund"),
    ]:
        c.post(
            "/api/transactions",
            json=dict(
                merchant="Netflix",
                amount=amount,
                kind=kind,
                date=date,
                category_id=category,
                account_id=d["accounts"][0]["id"],
            ),
        ).raise_for_status()
    assert all(o["monthly"] == o["annual"] == 0 for o in report("2026-12"))

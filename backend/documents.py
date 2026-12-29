import asyncio
import re
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Literal
from uuid import uuid4

import httpx
from fastapi import HTTPException
from sarvamai.core.api_error import ApiError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import extraction
import merchants
from db import Category, Document, MerchantRule

Kind = Literal[
    "Bank statement",
    "Credit card statement",
    "UPI screenshot",
    "Shopping receipt",
    "Utility bill",
]
ACTIVE = ("Uploaded", "Processing")
TIMEOUT = 180


def clock():
    return datetime.now(UTC).replace(tzinfo=None)


def serialize(doc, detail=False):
    info = dict(
        id=doc.id,
        name=doc.name,
        kind=doc.kind,
        state=doc.state,
        error=doc.error,
        started=doc.started.isoformat() + "Z",
        count=len(doc.drafts or []),
        linked=sum("linked_id" in r for r in (doc.drafts or [])),
        imported=doc.imported or [],
    )
    if detail:
        info["rows"] = doc.drafts or []
    return info


def expire(db, uid):
    stale = clock() - timedelta(seconds=TIMEOUT + 15)
    db.execute(
        update(Document)
        .where(
            Document.user_id == uid,
            Document.state.in_(ACTIVE),
            Document.started < stale,
        )
        .values(
            state="Failed",
            error="Processing interrupted. Upload the same file to retry.",
        )
    )
    db.commit()


def submit(db, uid, name, kind, data, tasks):
    expire(db, uid)
    digest = sha256(data).hexdigest()
    doc = db.scalar(
        select(Document)
        .where(Document.user_id == uid, Document.digest == digest)
        .with_for_update()
    )
    if doc and doc.state != "Failed":
        return {**serialize(doc), "duplicate": True}
    if not doc:
        doc = Document(user_id=uid, digest=digest)
        db.add(doc)
    doc.name = name
    doc.kind = kind
    doc.started = clock()
    doc.attempt = str(uuid4())
    doc.state = "Uploaded"
    doc.error = None
    try:
        db.flush()
        info = serialize(doc)
        tasks.add_task(
            process,
            db.get_bind(),
            uid,
            doc.id,
            doc.attempt,
            kind,
            Path(name).suffix.lower(),
            data,
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This document has already been submitted.") from None
    return info


def clean(value):
    return (
        str(value).strip()
        if isinstance(value, (str, int, float)) and not isinstance(value, bool)
        else ""
    )


def amount_text(value):
    raw = re.sub(r"^(₹|INR|Rs\.?)\s*", "", clean(value), flags=re.I)
    if len(raw) > 24 or not re.fullmatch(
        r"(?:\d{1,11}|\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?", raw
    ):
        return ""
    number = Decimal(raw.replace(",", ""))
    return f"{number:.2f}" if 0 < number <= 10**10 else ""


def parse(result):
    rows = result.get("transactions") if isinstance(result, dict) else None
    if not isinstance(rows, list) or not 1 <= len(rows) <= 500:
        raise extraction.ExtractionError(
            "No usable transactions or more than 500 rows. Try a shorter, clearer file."
        )
    drafts = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise extraction.ExtractionError("Unexpected transaction structure.")
        raw = {key: clean(row.get(key)) for key in extraction.FIELDS}
        try:
            day = date.fromisoformat(raw["date"]).isoformat()
        except ValueError:
            day = ""
        direction = raw["direction"].lower()
        if direction not in ("debit", "credit"):
            direction = ""
        currency = raw["currency"].upper()
        if currency in ("₹", "RS", "RS."):
            currency = "INR"
        name = raw["merchant"]
        drafts.append(
            dict(
                index=i,
                date=day,
                merchant=name,
                amount=amount_text(raw["amount"]),
                direction=direction,
                currency=currency,
                reference=raw["reference"],
                kind=merchants.kind_for(name, direction),
                original=raw,
            )
        )
    return drafts


def remember(db, uid, name, category_id):
    key = merchants.normalized(name)
    if not key:
        return
    item = db.scalar(
        select(MerchantRule).where(
            MerchantRule.user_id == uid, MerchantRule.merchant == key
        )
    )
    if not item:
        item = MerchantRule(user_id=uid, merchant=key)
    item.category_id = category_id
    db.add(item)


async def categorize(engine, uid, rows, kind=None):
    with Session(engine) as db:
        rules = {
            r.merchant: r.category_id
            for r in db.scalars(select(MerchantRule).where(MerchantRule.user_id == uid))
        }
        categories = {
            c.name: c.id
            for c in db.scalars(select(Category).where(Category.user_id == uid))
        }
    ambiguous = []
    for row in rows:
        name = row["merchant"]
        mapped = rules.get(merchants.normalized(name))
        label = merchants.category(name)
        if (
            kind == "Credit card statement"
            and row["direction"] == "credit"
            and row["kind"] == "income"
            and merchants.normalized(name).startswith("payment received")
        ):
            label = "Internal"
            row["kind"] = "repayment"
        row["category_id"] = mapped or categories.get(label)
        row["basis"] = (
            "Your rule" if mapped else "Merchant rule" if label else "Check category"
        )
        if name and not row["category_id"] and name not in ambiguous:
            ambiguous.append(name)
    suggestions = await merchants.suggest(ambiguous[:30])
    for row in rows:
        if not row["category_id"]:
            label = suggestions.get(row["merchant"])
            row["category_id"] = categories.get(label, categories["Other"])
            if label:
                row["basis"] = "Sarvam 105B"
    return rows


def process(engine, uid, key, attempt, kind, suffix, data):
    def transition(old, **values):
        with Session(engine) as db:
            changed = db.execute(
                update(Document)
                .where(
                    Document.user_id == uid,
                    Document.id == key,
                    Document.attempt == attempt,
                    Document.state == old,
                )
                .values(**values)
            ).rowcount
            db.commit()
            return changed

    if not transition("Uploaded", state="Processing"):
        return

    async def work():
        async with asyncio.timeout(TIMEOUT):
            job, result = await extraction.extract(data, suffix, kind, attempt)
            drafts = await categorize(engine, uid, parse(result), kind)
            return dict(
                state="Needs Review", provider_id=job, result=result, drafts=drafts
            )

    try:
        values = asyncio.run(work())
    except (TimeoutError, httpx.TimeoutException):
        values = dict(
            state="Failed", error="Processing timed out. Upload the same file to retry."
        )
    except ApiError as exc:
        values = dict(
            state="Failed",
            error=f"Sarvam returned HTTP {exc.status_code}. Check access, credits and file format before retrying.",
        )
    except ValueError as exc:
        values = dict(
            state="Failed",
            error=str(exc)
            if isinstance(exc, extraction.ExtractionError)
            else "Invalid extraction response.",
        )
    except Exception:
        values = dict(
            state="Failed", error="Extraction failed. Please retry with a clearer file."
        )
    transition("Processing", **values)

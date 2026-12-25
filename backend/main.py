from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

import assistant
import finance
from db import (
    Account,
    Category,
    Preferences,
    Profile,
    Transaction,
    User,
    database,
    settings,
)

app = FastAPI()
DB = Annotated[Session, Depends(database)]
hasher = PasswordHasher()
Month = Annotated[str, Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]


@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/ready")
def ready(db: DB):
    try:
        db.execute(text("select id from transactions limit 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "ready"}


def now():
    return datetime.now(UTC).replace(tzinfo=None)


def digest(token):
    return sha256(token.encode()).hexdigest()


def current(db: DB, session: str = Cookie("")):
    user = db.scalar(
        select(User).where(User.token_hash == digest(session), User.expires > now())
    )
    if not user:
        raise HTTPException(401, "Please sign in.")
    return user


Owner = Annotated[User, Depends(current)]


class Credentials(BaseModel):
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=254)
    password: str = Field(min_length=10, max_length=128)


def sign_in(db, user, response):
    token = token_urlsafe(32)
    user.token_hash = digest(token)
    user.expires = now() + timedelta(hours=12)
    db.commit()
    response.set_cookie(
        "session",
        token,
        httponly=True,
        secure=settings.secure_cookie,
        samesite="strict",
        max_age=43200,
        path="/api",
    )
    return {"demo": user.demo}


def create(db, user, response):
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Email already registered.") from None
    db.add_all(
        [
            Preferences(user_id=user.id),
            Profile(user_id=user.id, monthly_income=4500000 if user.demo else 0),
        ]
    )
    finance.provision(db, user)
    return sign_in(db, user, response)


@app.post("/api/demo")
def demo(db: DB, response: Response):
    return create(db, User(demo=True), response)


@app.post("/api/register")
def register(body: Credentials, db: DB, response: Response):
    return create(
        db,
        User(email=body.email.lower(), password=hasher.hash(body.password)),
        response,
    )


@app.post("/api/login")
def login(body: Credentials, db: DB, response: Response):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    try:
        if user and hasher.verify(user.password, body.password):
            return sign_in(db, user, response)
    except VerificationError:
        pass
    raise HTTPException(401, "Invalid credentials.")


@app.post("/api/logout")
def logout(db: DB, user: Owner, response: Response):
    user.token_hash = None
    db.commit()
    response.delete_cookie("session", path="/api")
    return {"ok": True}


def owned(model, user):
    return select(model).where(model.user_id == user.id)


def ledger(db, user):
    return (
        db.scalars(owned(Account, user).order_by(Account.id)).all(),
        db.scalars(owned(Category, user).order_by(Category.id)).all(),
        db.scalars(
            owned(Transaction, user).order_by(
                Transaction.date.desc(), Transaction.id.desc()
            )
        ).all(),
    )


@app.get("/api/dashboard")
def dashboard(db: DB, user: Owner, month: Month | None = None):
    accounts, categories, rows = ledger(db, user)
    months = sorted({finance.month(t) for t in rows} or {date.today().isoformat()[:7]})
    selected = month or months[-1]
    if selected not in months:
        months = sorted([*months, selected])

    def options(items):
        return [dict(id=i.id, name=i.name) for i in items]

    return dict(
        demo=user.demo,
        summary=finance.summary(accounts, categories, rows, selected),
        trends=finance.trends(rows, months),
        accounts=options(accounts),
        categories=options(categories),
    )


@app.get("/api/transactions")
def transactions(db: DB, user: Owner, month: Month | None = None):
    rows = ledger(db, user)[2]
    return [t for t in rows if month is None or finance.month(t) == month]


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    merchant: str = Field(min_length=1, max_length=90)
    amount: int = Field(gt=0, le=10**12, strict=True)
    kind: Literal["income", "expense", "transfer", "repayment", "refund"]
    date: date
    account_id: int
    category_id: int
    destination_id: int | None = None


def find(db, user, model, key):
    item = db.scalar(owned(model, user).where(model.id == key))
    if not item:
        raise HTTPException(404, "Record unavailable.")
    return item


def save(db, user, item, body):
    find(db, user, Account, body.account_id)
    find(db, user, Category, body.category_id)
    internal = body.kind in ("transfer", "repayment")
    if (
        internal != (body.destination_id is not None)
        or body.destination_id == body.account_id
    ):
        raise HTTPException(422, "Check destination account.")
    if internal:
        find(db, user, Account, body.destination_id)
    for key, value in body.model_dump().items():
        setattr(item, key, value)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.post("/api/transactions")
def insert(body: Entry, db: DB, user: Owner):
    return save(db, user, Transaction(user_id=user.id), body)


@app.put("/api/transactions/{key}")
def update(key: int, body: Entry, db: DB, user: Owner):
    return save(db, user, find(db, user, Transaction, key), body)


@app.delete("/api/transactions/{key}")
def delete(key: int, db: DB, user: Owner):
    db.delete(find(db, user, Transaction, key))
    db.commit()
    return {"ok": True}


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=800)
    month: Month


@app.post("/api/chat")
def chat(body: Question, db: DB, user: Owner):
    summary = finance.summary(*ledger(db, user), body.month)
    db.rollback()
    return {"answer": assistant.ask(body.question, summary)}

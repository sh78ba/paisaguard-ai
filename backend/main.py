import json
import re
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import (
    BackgroundTasks,
    Cookie,
    Depends,
    FastAPI,
    Form,
    HTTPException,
    Response,
    UploadFile,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

import agent
import assistant
import documents
import extraction
import finance
import insights
import leaks
import playback
import purchase
import reconcile
import speech
import twin
from db import (
    Account,
    Category,
    Conversation,
    Decision,
    Document,
    Goal,
    Preferences,
    Profile,
    SavingAction,
    Transaction,
    User,
    database,
    settings,
)
from guard import Guard
from statement import statement

app = FastAPI(
    debug=False,
    docs_url=None if settings.secure_cookie else "/docs",
    redoc_url=None,
    openapi_url=None if settings.secure_cookie else "/openapi.json",
)
app.add_middleware(Guard)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
    allow_credentials=True,
)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    # Never echo rejected passwords, financial records or uploaded file contents.
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {"loc": e["loc"], "msg": "Invalid value"} for e in exc.errors()[:5]
            ]
        },
    )


DB = Annotated[Session, Depends(database)]
hasher = PasswordHasher()
Month = Annotated[str, Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]


@app.middleware("http")
async def no_cache(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/ready")
def ready(db: DB):
    try:
        if db.scalar(text("select version_num from alembic_version")) != "d4_planning":
            raise HTTPException(503, "Migration required.")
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
    model_config = ConfigDict(extra="forbid")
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

    report = opportunities(db, user, rows, categories, selected)
    summary = finance.summary(accounts, categories, rows, selected)
    return dict(
        health=insights.health(summary, goals_for(db, user), report),
        demo=user.demo,
        leaks=report,
        summary=summary,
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


def validate_destination(body):
    internal = body.kind in ("transfer", "repayment")
    if (
        internal != (body.destination_id is not None)
        or body.destination_id == body.account_id
    ):
        raise HTTPException(422, "Check destination account.")
    return internal


def apply_entry(db, user, item, body):
    find(db, user, Account, body.account_id)
    find(db, user, Category, body.category_id)
    internal = validate_destination(body)
    if internal:
        find(db, user, Account, body.destination_id)
    for key, value in body.model_dump().items():
        setattr(item, key, value)
    db.add(item)


def save(db, user, item, body):
    corrected = item.id and item.category_id != body.category_id
    apply_entry(db, user, item, body)
    if corrected:
        documents.remember(db, user.id, body.merchant, body.category_id)
    if item.document_id and body.kind not in ("transfer", "repayment"):
        item.direction = "credit" if body.kind in ("refund", "income") else "debit"
    db.commit()
    db.refresh(item)
    return item


@app.post("/api/transactions")
def insert(body: Entry, db: DB, user: Owner):
    return save(db, user, Transaction(user_id=user.id), body)


@app.put("/api/transactions/{key}")
def update_transaction(key: int, body: Entry, db: DB, user: Owner):
    return save(db, user, find(db, user, Transaction, key), body)


@app.delete("/api/transactions/{key}")
def delete(key: int, db: DB, user: Owner):
    db.delete(find(db, user, Transaction, key))
    db.commit()
    return {"ok": True}


class Question(BaseModel):
    @field_validator("question")
    @classmethod
    def no_credentials(cls, value):
        if re.search(
            r"(?i)\b(otp|cvv|cvc|upi[ -]?pin|bank(?:ing)? password|one[ -]?time password)\b",
            value,
        ):
            raise ValueError("Never share payment credentials.")
        return value

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=800)
    month: Month


@app.post("/api/chat")
def chat(body: Question, db: DB, user: Owner):
    summary = finance.summary(*ledger(db, user), body.month)
    db.rollback()
    return {"answer": assistant.ask(body.question, summary)}


@app.get("/api/documents/demo.pdf")
def sample(user: Owner):
    return Response(
        statement(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="Aranya-December-2026.pdf"'
        },
    )


@app.post("/api/documents", status_code=202)
def upload(
    kind: documents.Kind,
    file: UploadFile,
    tasks: BackgroundTasks,
    db: DB,
    user: Owner,
    consent: Annotated[bool, Form()] = False,
):
    name = (file.filename or "").replace("\\", "/").split("/")[-1]
    try:
        if not consent:
            raise HTTPException(
                422, "Consent is required before sending a document to Sarvam."
            )
        data = file.file.read(extraction.LIMIT + 1)
        if len(name) > 160 or not name.isprintable():
            raise ValueError("Invalid file name.")
        extraction.validate_file(name, file.content_type, data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    finally:
        file.file.close()
    return documents.submit(db, user.id, name, kind, data, tasks)


@app.get("/api/documents")
def documents_list(db: DB, user: Owner):
    documents.expire(db, user.id)
    return [
        documents.serialize(doc)
        for doc in db.scalars(owned(Document, user).order_by(Document.started.desc()))
    ]


@app.get("/api/documents/{key}")
def document_detail(key: int, db: DB, user: Owner):
    documents.expire(db, user.id)
    return documents.serialize(find(db, user, Document, key), True)


@app.delete("/api/documents/{key}")
def remove_document(key: int, db: DB, user: Owner):
    documents.expire(db, user.id)
    doc = db.scalar(owned(Document, user).where(Document.id == key).with_for_update())
    if doc is None:
        raise HTTPException(404, "Document unavailable.")
    if doc.state in documents.ACTIVE:
        raise HTTPException(409, "Wait for processing to finish before deleting.")
    db.execute(
        update(Transaction)
        .where(Transaction.user_id == user.id, Transaction.document_id == key)
        .values(document_id=None, source_index=None)
    )
    db.delete(doc)
    db.commit()
    return {"ok": True}


class ConfirmRow(Entry):
    match_id: Annotated[int, Field(strict=True, gt=0)] | Literal["separate"] | None = (
        None
    )
    index: int = Field(ge=0, strict=True)
    reference: str = Field(max_length=120)
    currency: Literal["INR"]
    direction: Literal["credit", "debit"]
    verified: Literal[True]


class ImportBody(BaseModel):
    rows: list[ConfirmRow] = Field(min_length=1, max_length=500)


@app.post("/api/documents/{key}/confirm")
def confirm(key: int, body: ImportBody, db: DB, user: Owner):
    db.scalar(owned_lock(user))
    doc = db.scalar(owned(Document, user).where(Document.id == key).with_for_update())
    if not doc:
        raise HTTPException(404, "Document unavailable.")
    if doc.state == "Completed":
        return documents.serialize(doc)
    if doc.state != "Needs Review":
        raise HTTPException(409, "Document is not ready.")
    seen = set()
    imported = []
    matches = {}
    used = set()
    drafts = list(doc.drafts)
    existing = list(
        db.scalars(
            owned(Transaction, user)
            .where(Transaction.amount.in_({r.amount for r in body.rows}))
            .with_for_update()
        )
    )
    accounts = {a.id: a.name for a in db.scalars(owned(Account, user))}
    categories = set(db.scalars(select(Category.id).where(Category.user_id == user.id)))
    for row in body.rows:
        if row.index >= len(doc.drafts) or row.index in seen:
            raise HTTPException(422, "Invalid source row.")
        seen.add(row.index)
        if row.kind in ("income", "refund", "expense") and (
            row.direction == "debit"
        ) != (row.kind == "expense"):
            raise HTTPException(422, "Check credit or debit and transaction type.")
        if (
            row.category_id not in categories
            or row.account_id not in accounts
            or (row.destination_id is not None and row.destination_id not in accounts)
        ):
            raise HTTPException(404, "Record unavailable.")
        validate_destination(row)
        options = [
            dict(
                id=t.id,
                date=t.date.isoformat(),
                merchant=t.merchant,
                account=accounts[t.account_id],
                reference=t.reference,
                reason=why,
            )
            for t in existing
            if (why := reconcile.reason(row, t))
        ]
        if options and row.match_id is None:
            matches[row.index] = options
            continue
        if isinstance(row.match_id, int):
            if row.match_id in used or not any(
                o["id"] == row.match_id for o in options
            ):
                raise HTTPException(
                    409, "Match changed or already linked. Review the file again."
                )
            used.add(row.match_id)
            drafts[row.index] = {**drafts[row.index], "linked_id": row.match_id}
            continue
        item = Transaction(
            user_id=user.id,
            document_id=key,
            source_index=row.index,
            reference=row.reference or None,
            currency=row.currency,
            direction=row.direction,
        )
        entry = Entry.model_validate(row.model_dump(include=set(Entry.model_fields)))
        apply_entry(db, user, item, entry)
        if row.category_id != doc.drafts[row.index]["category_id"]:
            documents.remember(db, user.id, row.merchant, row.category_id)
        db.flush()
        imported.append(item.id)
    if matches:
        db.rollback()
        raise HTTPException(409, {"matches": matches})
    doc.drafts = drafts
    doc.state = "Completed"
    doc.imported = imported
    db.commit()
    return documents.serialize(doc)


def opportunities(db, user, rows, categories, month):
    statuses = {d.opportunity: d.status for d in db.scalars(owned(Decision, user))}
    return leaks.analyze(rows, categories, month, statuses)


class Choice(BaseModel):
    month: Month
    status: Literal["Accepted", "Dismissed", "Pending"]


@app.put("/api/leaks/{key}")
def choose(key: str, body: Choice, db: DB, user: Owner):
    db.scalar(select(User).where(User.id == user.id).with_for_update())
    _, categories, rows = ledger(db, user)
    items = opportunities(db, user, rows, categories, body.month)["items"]
    if not any(o["id"] == key for o in items):
        raise HTTPException(404, "Opportunity unavailable. Refresh your overview.")
    choice = db.scalar(owned(Decision, user).where(Decision.opportunity == key))
    if not choice:
        choice = Decision(user_id=user.id, opportunity=key)
    choice.status = body.status
    db.add(choice)
    db.commit()
    return {"status": choice.status}


class PurchaseRequest(purchase.Purchase):
    month: Month


@app.post("/api/purchase")
def simulate(body: PurchaseRequest, db: DB, user: Owner):
    try:
        return purchase.simulate(
            finance.summary(*ledger(db, user), body.month), body, goals_for(db, user)
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from None


@app.post("/api/speech")
def speech_input(language: speech.Language, file: UploadFile, user: Owner):
    try:
        data = file.file.read(speech.LIMIT + 1)
    finally:
        file.file.close()
    return speech.transcribe(data, language)


@app.get("/api/history")
def history(month: Month, db: DB, user: Owner):
    items = db.scalars(
        owned(Conversation, user)
        .where(Conversation.month == month)
        .order_by(Conversation.id.desc())
        .limit(50)
    ).all()
    return [
        dict(id=t.id, question=t.question, answer=t.answer, results=t.results)
        for t in reversed(items)
    ]


def frame(event, value):
    return f"event: {event}\ndata: {json.dumps(value)}\n\n"


@app.post("/api/agent")
def stream(body: Question, db: DB, user: Owner):
    accounts, categories, rows = ledger(db, user)
    month = body.month
    uid = user.id
    prior = purchase.shift(month, -1)
    previous = [r for r in rows if prior and finance.month(r) == prior[:7]]
    context = dict(
        summary=finance.summary(accounts, categories, rows, month),
        transactions=[
            dict(
                date=r.date.isoformat(),
                merchant=r.merchant,
                amount=r.amount,
                kind=r.kind,
            )
            for r in rows
            if finance.month(r) == month
        ],
        previous=finance.total_expenses(previous) if previous else None,
        leaks=opportunities(db, user, rows, categories, month),
    )
    context["goals"] = goals_for(db, user)
    context["plan"] = twin.plan(
        context["summary"],
        context["goals"],
        context["leaks"],
        actions_for(db, user, month),
    )
    for g in context["goals"]:
        db.expunge(g)
    engine = db.get_bind()
    db.rollback()

    def events():
        results = []
        answer = ""
        try:
            for event, value in agent.run(body.question, context):
                if event == "result":
                    results.append(value)
                elif event == "delta":
                    answer += value
                yield frame(event, value)
            with Session(engine) as write:
                turn = Conversation(
                    user_id=uid,
                    month=month,
                    question=body.question,
                    answer=answer.strip(),
                    results=results,
                    created=now(),
                )
                write.add(turn)
                write.flush()
                turn_id = turn.id
                write.commit()
            yield frame("saved", turn_id)
            yield frame("done", True)
        except HTTPException as e:
            yield frame("error", dict(message=e.detail, status=e.status_code))
            yield frame("done", False)
        except Exception:
            yield frame(
                "error",
                dict(
                    message="Unable to complete the response. Please retry.", status=500
                ),
            )
            yield frame("done", False)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store, no-transform"},
    )


def goals_for(db, user):
    return list(db.scalars(owned(Goal, user).order_by(Goal.id)))


def actions_for(db, user, month):
    return {
        a.key: a
        for a in db.scalars(
            owned(SavingAction, user).where(SavingAction.month == month)
        )
    }


def build_plan(db, user, month):
    accounts, categories, rows = ledger(db, user)
    summary = finance.summary(accounts, categories, rows, month)
    return twin.plan(
        summary,
        goals_for(db, user),
        opportunities(db, user, rows, categories, month),
        actions_for(db, user, month),
    )


@app.get("/api/planner")
def planner(month: Month, db: DB, user: Owner):
    summary = finance.summary(*ledger(db, user), month)
    goals = goals_for(db, user)
    return dict(
        goals=twin.project(summary, goals, twin.Projection())["goals"],
        plan=build_plan(db, user, month),
    )


@app.post("/api/twin")
def forecast(month: Month, body: twin.Projection, db: DB, user: Owner):
    try:
        return twin.compare(
            finance.summary(*ledger(db, user), month), goals_for(db, user), body
        )
    except ValueError as error:
        raise HTTPException(422, str(error)) from None


def save_goal(db, user, body, month, key=None):
    db.scalar(owned_lock(user))
    item = find(db, user, Goal, key) if key is not None else Goal(user_id=user.id)
    others = sum(g.allocated for g in goals_for(db, user) if g.id != key)
    balance = finance.summary(*ledger(db, user), month)["balance"]
    if body.allocated + others > max(0, balance) and body.allocated > (
        item.allocated or 0
    ):
        raise HTTPException(
            422, "Goal allocations cannot exceed the selected closing balance."
        )
    for field, value in body.model_dump().items():
        setattr(item, field, value)
    db.add(item)
    db.commit()
    return {"id": item.id}


def owned_lock(user):
    return select(User).where(User.id == user.id).with_for_update()


@app.post("/api/goals")
def add_goal(body: twin.GoalInput, month: Month, db: DB, user: Owner):
    return save_goal(db, user, body, month)


@app.put("/api/goals/{key}")
def edit_goal(key: int, body: twin.GoalInput, month: Month, db: DB, user: Owner):
    return save_goal(db, user, body, month, key)


@app.delete("/api/goals/{key}")
def delete_goal(key: int, db: DB, user: Owner):
    db.delete(find(db, user, Goal, key))
    db.commit()
    return {"ok": True}


class ActionChoice(twin.Strict):
    month: Month
    state: Literal["Accepted", "Dismissed", "Completed", "Pending"]
    confirmed: twin.Money = 0


@app.put("/api/actions/{key}")
def update_action(key: str, body: ActionChoice, db: DB, user: Owner):
    db.scalar(owned_lock(user))
    item = next(
        (i for i in build_plan(db, user, body.month)["items"] if i["key"] == key), None
    )
    if not item:
        raise HTTPException(404, "Action unavailable. Refresh your plan.")
    record = actions_for(db, user, body.month).get(key)
    if body.confirmed and (
        body.state != "Completed"
        or not record
        or record.state != "Completed"
        or key.endswith("-reserve")
    ):
        raise HTTPException(
            422, "Complete the action before confirming actual savings."
        )
    if not record:
        record = SavingAction(
            user_id=user.id, key=key, month=body.month, title=item["title"]
        )
    record.state = body.state
    record.confirmed = body.confirmed
    db.add(record)
    db.commit()
    return {"ok": True}


@app.post("/api/playback")
def speak(key: int, language: playback.Language, db: DB, user: Owner):
    turn = find(db, user, Conversation, key)
    db.expunge(turn)
    db.rollback()
    return Response(playback.audio(turn, language), media_type="audio/wav")


@app.post("/api/prioritize")
def rank(month: Month, db: DB, user: Owner):
    health = dashboard(db, user, month)["health"]
    db.rollback()
    return {"index": insights.prioritize(health["ideas"]), "ideas": health["ideas"]}

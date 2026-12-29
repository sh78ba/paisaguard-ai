from datetime import date, datetime
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

BACKEND = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND.parent / ".env", BACKEND / ".env"),
        env_ignore_empty=True,
        extra="ignore",
    )
    database_url: str
    sarvam_api_key: SecretStr | None = None
    app_origin: str = ""
    sarvam_timeout: float = 20

    @property
    def origins(self):
        if self.app_origin:
            return [self.app_origin.rstrip("/")]
        if self.secure_cookie:
            return []
        return [
            f"http://{host}:{port}"
            for host in ("localhost", "127.0.0.1")
            for port in (3000, 3004)
        ]

    @field_validator("database_url")
    @classmethod
    def driver(cls, url):
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix) :]
        return url

    secure_cookie: bool = False


settings = Settings()
engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True)


def database():
    with Session(engine) as session:
        yield session


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str | None] = mapped_column(unique=True)
    password: Mapped[str | None]
    demo: Mapped[bool] = mapped_column(default=False)
    token_hash: Mapped[str | None] = mapped_column(unique=True)
    expires: Mapped[datetime | None]


class Profile(Base):
    __tablename__ = "financial_profiles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    monthly_income: Mapped[int] = mapped_column(BigInteger, default=0)


class Preferences(Base):
    __tablename__ = "user_preferences"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    locale: Mapped[str] = mapped_column(default="en-IN")
    currency: Mapped[str] = mapped_column(default="INR")


class Owned:
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)


class Account(Owned, Base):
    __tablename__ = "accounts"
    __table_args__ = (UniqueConstraint("user_id", "id"),)
    name: Mapped[str]
    opening: Mapped[int] = mapped_column(BigInteger, default=0)


class Category(Owned, Base):
    __tablename__ = "transaction_categories"
    __table_args__ = (
        UniqueConstraint("user_id", "id"),
        UniqueConstraint("user_id", "name"),
    )
    name: Mapped[str]


class Transaction(Owned, Base):
    __tablename__ = "transactions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "account_id"], ["accounts.user_id", "accounts.id"]
        ),
        ForeignKeyConstraint(
            ["user_id", "destination_id"], ["accounts.user_id", "accounts.id"]
        ),
        ForeignKeyConstraint(
            ["user_id", "category_id"],
            ["transaction_categories.user_id", "transaction_categories.id"],
        ),
        ForeignKeyConstraint(
            ["user_id", "document_id"],
            ["documents.user_id", "documents.id"],
            name="fk_document_owner",
        ),
        UniqueConstraint("document_id", "source_index", name="uq_document_row"),
        CheckConstraint("amount > 0"),
        CheckConstraint(
            "(kind IN ('transfer','repayment') AND destination_id IS NOT NULL AND destination_id <> account_id) OR (kind IN ('income','expense','refund') AND destination_id IS NULL)"
        ),
    )
    document_id: Mapped[int | None]
    source_index: Mapped[int | None]
    reference: Mapped[str | None]
    currency: Mapped[str | None]
    direction: Mapped[str | None]
    account_id: Mapped[int]
    destination_id: Mapped[int | None]
    category_id: Mapped[int]
    merchant: Mapped[str]
    kind: Mapped[str]
    amount: Mapped[int] = mapped_column(BigInteger)
    date: Mapped[date]


class Document(Owned, Base):
    __tablename__ = "documents"
    __table_args__ = (
        UniqueConstraint("user_id", "digest"),
        UniqueConstraint("user_id", "id"),
    )
    name: Mapped[str]
    kind: Mapped[str]
    digest: Mapped[str]
    state: Mapped[str]
    attempt: Mapped[str]
    started: Mapped[datetime]
    provider_id: Mapped[str | None]
    error: Mapped[str | None]
    result: Mapped[dict | None] = mapped_column(JSON)
    drafts: Mapped[list | None] = mapped_column(JSON)
    imported: Mapped[list | None] = mapped_column(JSON)


class MerchantRule(Owned, Base):
    __tablename__ = "merchant_rules"
    __table_args__ = (
        UniqueConstraint("user_id", "merchant"),
        ForeignKeyConstraint(
            ["user_id", "category_id"],
            ["transaction_categories.user_id", "transaction_categories.id"],
        ),
    )
    merchant: Mapped[str]
    category_id: Mapped[int]


class Decision(Owned, Base):
    __tablename__ = "leak_decisions"
    __table_args__ = (UniqueConstraint("user_id", "opportunity"),)
    opportunity: Mapped[str]
    status: Mapped[str]


class Conversation(Owned, Base):
    __tablename__ = "conversations"
    month: Mapped[str]
    question: Mapped[str]
    answer: Mapped[str]
    results: Mapped[list] = mapped_column(JSON)
    created: Mapped[datetime]


class Goal(Owned, Base):
    __tablename__ = "goals"
    kind: Mapped[str]
    target: Mapped[int] = mapped_column(BigInteger)
    allocated: Mapped[int] = mapped_column(BigInteger)
    monthly: Mapped[int] = mapped_column(BigInteger)
    deadline: Mapped[date]
    priority: Mapped[int]


class SavingAction(Owned, Base):
    __tablename__ = "saving_actions"
    __table_args__ = (UniqueConstraint("user_id", "key"),)
    month: Mapped[str]
    title: Mapped[str]
    key: Mapped[str]
    state: Mapped[str]
    confirmed: Mapped[int] = mapped_column(BigInteger, default=0)

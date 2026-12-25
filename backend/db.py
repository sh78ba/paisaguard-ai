from datetime import date, datetime
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (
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
    sarvam_timeout: float = 20
    secure_cookie: bool = False


settings = Settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)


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
        CheckConstraint("amount > 0"),
        CheckConstraint(
            "(kind IN ('transfer','repayment') AND destination_id IS NOT NULL AND destination_id <> account_id) OR (kind IN ('income','expense','refund') AND destination_id IS NULL)"
        ),
    )
    account_id: Mapped[int]
    destination_id: Mapped[int | None]
    category_id: Mapped[int]
    merchant: Mapped[str]
    kind: Mapped[str]
    amount: Mapped[int] = mapped_column(BigInteger)
    date: Mapped[date]

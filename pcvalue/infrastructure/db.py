"""SQLAlchemy persistence stays in the infrastructure layer."""

import os
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, create_engine, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker
from sqlalchemy.types import JSON

from pcvalue.domain.entities import PredictionRecord


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class UserRow(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    predictions: Mapped[list["PredictionRow"]] = relationship(
        back_populates="user", cascade="all,delete-orphan"
    )


class PredictionRow(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    input_data: Mapped[dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    prediction: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    user: Mapped[UserRow] = relationship(back_populates="predictions")


def make_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    url = database_url or os.environ.get(
        "DATABASE_URL", "postgresql+psycopg://pcvalue:pcvalue@localhost:5432/pcvalue"
    )
    engine = create_engine(url, pool_pre_ping=True)
    return sessionmaker(bind=engine, expire_on_commit=False)


class SqlAlchemyAccountRepo:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, username: str, password_hash: str) -> int:
        user = UserRow(username=username, hashed_password=password_hash)
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user.id

    def get_by_username(self, username: str) -> tuple[int, str] | None:
        user = self.session.scalar(select(UserRow).where(UserRow.username == username))
        return (user.id, user.hashed_password) if user else None

    def get_by_id(self, user_id: int) -> tuple[int, str] | None:
        user = self.session.get(UserRow, user_id)
        return (user.id, user.username) if user else None


class SqlAlchemyHistoryRepo:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, user_id: int, data: dict[str, object], amount_eur: float) -> None:
        row = PredictionRow(user_id=user_id, input_data=data, prediction=Decimal(f"{amount_eur:.2f}"))
        self.session.add(row)
        self.session.commit()

    def for_user(self, user_id: int) -> list[PredictionRecord]:
        stmt = (
            select(PredictionRow)
            .where(PredictionRow.user_id == user_id)
            .order_by(PredictionRow.created_at.desc(), PredictionRow.id.desc())
            .limit(50)
        )
        rows = self.session.scalars(stmt).all()
        return [
            PredictionRecord(r.id, r.user_id, dict(r.input_data), r.prediction, r.created_at) for r in rows
        ]

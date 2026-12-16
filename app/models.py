import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

STATUSES = (
    "draft",
    "on_inspection",
    "inspected",
    "sent_to_supplier",
    "satisfied",
    "rejected",
    "expired",
    "cancelled",
)


def now() -> datetime:
    return datetime.now(timezone.utc)


def status_check() -> str:
    values = ", ".join(f"'{s}'" for s in STATUSES)
    return f"status IN ({values})"


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint(status_check(), name="ck_claims_status"),
        CheckConstraint("defect_qty >= 0", name="ck_claims_defect_qty"),
        CheckConstraint("claim_amount >= 0", name="ck_claims_amount"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=now, onupdate=now
    )

    supplier_name: Mapped[str] = mapped_column(String(200), nullable=False)
    batch_number: Mapped[str] = mapped_column(String(50), nullable=False)
    delivery_date: Mapped[date] = mapped_column(Date, nullable=False)
    defect_type: Mapped[str] = mapped_column(String(50), nullable=False)
    defect_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    claim_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    warehouse_result: Mapped[str | None] = mapped_column(String(20))
    legal_result: Mapped[str | None] = mapped_column(String(20))
    response_deadline: Mapped[date | None] = mapped_column(Date)


class ClaimHistory(Base):
    __tablename__ = "claim_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("claims.id"), nullable=False, index=True
    )
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(32))
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(32), nullable=False)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=now)

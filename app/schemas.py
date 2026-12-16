import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ClaimCreate(BaseModel):
    supplier_name: str = Field(min_length=1, max_length=200)
    batch_number: str = Field(min_length=1, max_length=50)
    delivery_date: date
    defect_type: str = Field(min_length=1, max_length=50)
    defect_qty: int = Field(ge=0)
    claim_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    comment: str | None = None


class ActionRequest(BaseModel):
    comment: str | None = None
    supplier_name: str | None = Field(default=None, min_length=1, max_length=200)
    batch_number: str | None = Field(default=None, min_length=1, max_length=50)
    delivery_date: date | None = None
    defect_type: str | None = Field(default=None, min_length=1, max_length=50)
    defect_qty: int | None = Field(default=None, ge=0)
    claim_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    warehouse_result: Literal["confirmed", "not_confirmed"] | None = None
    legal_result: Literal["approved", "need_rework"] | None = None


class ClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    number: str
    status: str
    created_at: datetime
    updated_at: datetime
    supplier_name: str
    batch_number: str
    delivery_date: date
    defect_type: str
    defect_qty: int
    claim_amount: Decimal
    warehouse_result: str | None
    legal_result: str | None
    response_deadline: date | None


class ClaimList(BaseModel):
    items: list[ClaimOut]
    total: int


class HistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime


class ActionsOut(BaseModel):
    status: str
    role: str
    actions: list[str]

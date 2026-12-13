from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models import CategoryType

Money = Field(gt=0, max_digits=12, decimal_places=2)


class TransactionCreate(BaseModel):
    category_id: int
    amount: Decimal = Money
    note: str | None = Field(default=None, max_length=255)
    txn_date: date = Field(default_factory=date.today)


class TransactionUpdate(BaseModel):
    category_id: int | None = None
    amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    note: str | None = Field(default=None, max_length=255)
    txn_date: date | None = None


class TransactionOut(BaseModel):
    id: int
    category_id: int
    category_name: str
    type: CategoryType
    amount: Decimal
    note: str | None
    txn_date: date


class TransactionPage(BaseModel):
    items: list[TransactionOut]
    total: int
    page: int
    page_size: int

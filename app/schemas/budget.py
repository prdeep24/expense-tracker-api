from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class BudgetCreate(BaseModel):
    category_id: int
    month: date | None = None  # koi bhi tarikh us mahine ki, na de to current month
    limit_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class BudgetUpdate(BaseModel):
    limit_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class BudgetOut(BaseModel):
    id: int
    category_id: int
    category_name: str
    month: date
    limit_amount: Decimal
    spent: Decimal
    remaining: Decimal
    percent_used: float
    status: str  # ok / warning / exceeded

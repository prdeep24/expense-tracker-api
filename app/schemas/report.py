from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class MonthlySummary(BaseModel):
    month: date
    income: Decimal
    expense: Decimal
    net: Decimal
    savings_rate: float | None  # income zero ho to None
    transaction_count: int


class CategoryShare(BaseModel):
    category_id: int
    category_name: str
    total: Decimal
    percent: float
    count: int


class CategoryBreakdown(BaseModel):
    month: date
    total_expense: Decimal
    items: list[CategoryShare]


class TrendPoint(BaseModel):
    month: date
    income: Decimal
    expense: Decimal
    net: Decimal

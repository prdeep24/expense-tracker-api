from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.report import CategoryBreakdown, MonthlySummary, TrendPoint
from app.services.budget_alerts import month_start
from app.services.reports import category_breakdown, monthly_summary, spending_trend

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/monthly", response_model=MonthlySummary)
def monthly(
    month: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return monthly_summary(db, user.id, month_start(month or date.today()))


@router.get("/categories", response_model=CategoryBreakdown)
def categories(
    month: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return category_breakdown(db, user.id, month_start(month or date.today()))


@router.get("/trend", response_model=list[TrendPoint])
def trend(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return spending_trend(db, user.id, months)

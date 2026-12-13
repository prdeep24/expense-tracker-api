from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Budget, Category, Notification, Transaction


def month_start(d: date) -> date:
    return d.replace(day=1)


def next_month(d: date) -> date:
    return (d.replace(day=1) + timedelta(days=32)).replace(day=1)


def spent_in_month(db: Session, user_id: int, category_id: int, month: date) -> Decimal:
    total = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.category_id == category_id,
            Transaction.txn_date >= month,
            Transaction.txn_date < next_month(month),
        )
    )
    return Decimal(total)


def sync_budget_alerts(db: Session, user_id: int, category_id: int, txn_date: date) -> None:
    """Budget ke hisaab se spent check karo, zaroorat ho to notification banao."""
    month = month_start(txn_date)
    budget = db.scalar(
        select(Budget).where(
            Budget.user_id == user_id,
            Budget.category_id == category_id,
            Budget.month == month,
        )
    )
    if budget is None:
        return

    spent = spent_in_month(db, user_id, category_id, month)
    percent = spent / budget.limit_amount * 100
    name = db.get(Category, category_id).name
    label = f"{name} budget for {month:%B %Y}"

    if percent >= 100:
        if not budget.warned_100:
            db.add(Notification(
                user_id=user_id,
                message=f"Budget exceeded: Rs {spent} spent of Rs {budget.limit_amount} in your {label}.",
            ))
        budget.warned_80 = True
        budget.warned_100 = True
    elif percent >= 80:
        if not budget.warned_80:
            db.add(Notification(
                user_id=user_id,
                message=f"Heads up: you have used {percent:.0f}% of your {label} (Rs {spent} of Rs {budget.limit_amount}).",
            ))
        budget.warned_80 = True
        budget.warned_100 = False
    else:
        budget.warned_80 = False
        budget.warned_100 = False

    db.commit()

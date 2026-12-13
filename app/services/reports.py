from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.models import Category, CategoryType, Transaction
from app.services.budget_alerts import month_start, next_month

ZERO = Decimal("0.00")


def previous_month(d: date) -> date:
    return (d.replace(day=1) - timedelta(days=1)).replace(day=1)


def monthly_summary(db: Session, user_id: int, month: date) -> dict:
    rows = db.execute(
        select(Category.type, func.sum(Transaction.amount), func.count(Transaction.id))
        .select_from(Transaction)
        .join(Category, Category.id == Transaction.category_id)
        .where(
            Transaction.user_id == user_id,
            Transaction.txn_date >= month,
            Transaction.txn_date < next_month(month),
        )
        .group_by(Category.type)
    ).all()

    income = expense = ZERO
    count = 0
    for kind, total, n in rows:
        count += n
        if kind == CategoryType.income:
            income = Decimal(total)
        else:
            expense = Decimal(total)

    net = income - expense
    savings_rate = round(float(net / income * 100), 1) if income > 0 else None
    return {
        "month": month,
        "income": income,
        "expense": expense,
        "net": net,
        "savings_rate": savings_rate,
        "transaction_count": count,
    }


def category_breakdown(db: Session, user_id: int, month: date) -> dict:
    total_col = func.sum(Transaction.amount)
    rows = db.execute(
        select(Category.id, Category.name, total_col, func.count(Transaction.id))
        .select_from(Transaction)
        .join(Category, Category.id == Transaction.category_id)
        .where(
            Transaction.user_id == user_id,
            Category.type == CategoryType.expense,
            Transaction.txn_date >= month,
            Transaction.txn_date < next_month(month),
        )
        .group_by(Category.id, Category.name)
        .order_by(total_col.desc())
    ).all()

    grand_total = sum((Decimal(r[2]) for r in rows), ZERO)
    items = [
        {
            "category_id": cid,
            "category_name": name,
            "total": Decimal(total),
            "percent": round(float(Decimal(total) / grand_total * 100), 1),
            "count": n,
        }
        for cid, name, total, n in rows
    ]
    return {"month": month, "total_expense": grand_total, "items": items}


def spending_trend(db: Session, user_id: int, months: int) -> list[dict]:
    current = month_start(date.today())
    first = current
    for _ in range(months - 1):
        first = previous_month(first)

    year_col = extract("year", Transaction.txn_date).label("y")
    month_col = extract("month", Transaction.txn_date).label("m")
    rows = db.execute(
        select(year_col, month_col, Category.type, func.sum(Transaction.amount))
        .select_from(Transaction)
        .join(Category, Category.id == Transaction.category_id)
        .where(
            Transaction.user_id == user_id,
            Transaction.txn_date >= first,
            Transaction.txn_date < next_month(current),
        )
        .group_by(year_col, month_col, Category.type)
    ).all()

    totals: dict[tuple[int, int], dict[str, Decimal]] = {}
    for y, m, kind, total in rows:
        bucket = totals.setdefault((int(y), int(m)), {"income": ZERO, "expense": ZERO})
        bucket[kind.value] = Decimal(total)

    # jis mahine mein kuch nahi hua, wahan bhi zero wali row chahiye (chart ke liye)
    points = []
    cursor = first
    while cursor <= current:
        bucket = totals.get((cursor.year, cursor.month), {"income": ZERO, "expense": ZERO})
        points.append(
            {
                "month": cursor,
                "income": bucket["income"],
                "expense": bucket["expense"],
                "net": bucket["income"] - bucket["expense"],
            }
        )
        cursor = next_month(cursor)
    return points

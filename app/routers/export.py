import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Category, CategoryType, Transaction, User

router = APIRouter(prefix="/export", tags=["export"])


def _safe(text: str | None) -> str:
    # =, +, -, @ se shuru hone wala text Excel mein formula ban sakta hai
    if text and text[0] in "=+-@\t\r":
        return "'" + text
    return text or ""


@router.get("/transactions.csv")
def export_transactions(
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: int | None = None,
    type: CategoryType | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conditions = [Transaction.user_id == user.id]
    if date_from:
        conditions.append(Transaction.txn_date >= date_from)
    if date_to:
        conditions.append(Transaction.txn_date <= date_to)
    if category_id:
        conditions.append(Transaction.category_id == category_id)
    if type:
        conditions.append(Category.type == type)

    rows = db.execute(
        select(
            Transaction.txn_date,
            Category.name,
            Category.type,
            Transaction.amount,
            Transaction.note,
        )
        .select_from(Transaction)
        .join(Category, Category.id == Transaction.category_id)
        .where(*conditions)
        .order_by(Transaction.txn_date, Transaction.id)
    ).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["date", "category", "type", "amount", "note"])
    for txn_date, name, kind, amount, note in rows:
        writer.writerow(
            [txn_date.isoformat(), _safe(name), kind.value, f"{amount:.2f}", _safe(note)]
        )

    return Response(
        content=buffer.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="transactions_{date.today()}.csv"'
        },
    )

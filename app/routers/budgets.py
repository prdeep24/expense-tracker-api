from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Budget, Category, CategoryType, Transaction, User
from app.schemas.budget import BudgetCreate, BudgetOut, BudgetUpdate
from app.services.budget_alerts import (
    month_start,
    next_month,
    spent_in_month,
    sync_budget_alerts,
)

router = APIRouter(prefix="/budgets", tags=["budgets"])


def _build_out(budget: Budget, category_name: str, spent: Decimal) -> BudgetOut:
    percent = float(spent / budget.limit_amount * 100)
    if percent >= 100:
        state = "exceeded"
    elif percent >= 80:
        state = "warning"
    else:
        state = "ok"
    return BudgetOut(
        id=budget.id,
        category_id=budget.category_id,
        category_name=category_name,
        month=budget.month,
        limit_amount=budget.limit_amount,
        spent=spent,
        remaining=budget.limit_amount - spent,
        percent_used=round(percent, 1),
        status=state,
    )


def _own_budget(db: Session, user: User, budget_id: int) -> Budget:
    budget = db.scalar(
        select(Budget).where(Budget.id == budget_id, Budget.user_id == user.id)
    )
    if budget is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Budget not found")
    return budget


@router.post("", response_model=BudgetOut, status_code=status.HTTP_201_CREATED)
def create_budget(
    data: BudgetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    category = db.scalar(
        select(Category).where(
            Category.id == data.category_id, Category.user_id == user.id
        )
    )
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    if category.type != CategoryType.expense:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Budgets can only be set on expense categories",
        )

    month = month_start(data.month or date.today())
    exists = db.scalar(
        select(Budget).where(
            Budget.user_id == user.id,
            Budget.category_id == category.id,
            Budget.month == month,
        )
    )
    if exists:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Budget already set for this category and month"
        )

    budget = Budget(
        user_id=user.id,
        category_id=category.id,
        month=month,
        limit_amount=data.limit_amount,
    )
    db.add(budget)
    db.commit()
    # pehle se kharcha ho chuka ho to turant alert check
    sync_budget_alerts(db, user.id, category.id, month)
    db.refresh(budget)
    return _build_out(budget, category.name, spent_in_month(db, user.id, category.id, month))


@router.get("", response_model=list[BudgetOut])
def list_budgets(
    month: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    month = month_start(month or date.today())

    rows = db.execute(
        select(Budget, Category.name)
        .join(Category, Category.id == Budget.category_id)
        .where(Budget.user_id == user.id, Budget.month == month)
        .order_by(Category.name)
    ).all()

    spent_rows = db.execute(
        select(Transaction.category_id, func.sum(Transaction.amount))
        .where(
            Transaction.user_id == user.id,
            Transaction.txn_date >= month,
            Transaction.txn_date < next_month(month),
        )
        .group_by(Transaction.category_id)
    ).all()
    spent_by_category = {cid: Decimal(total) for cid, total in spent_rows}

    return [
        _build_out(b, name, spent_by_category.get(b.category_id, Decimal("0")))
        for b, name in rows
    ]


@router.patch("/{budget_id}", response_model=BudgetOut)
def update_budget(
    budget_id: int,
    data: BudgetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    budget = _own_budget(db, user, budget_id)
    budget.limit_amount = data.limit_amount
    db.commit()
    sync_budget_alerts(db, user.id, budget.category_id, budget.month)
    db.refresh(budget)
    name = db.get(Category, budget.category_id).name
    return _build_out(budget, name, spent_in_month(db, user.id, budget.category_id, budget.month))


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    budget = _own_budget(db, user, budget_id)
    db.delete(budget)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, contains_eager

from app.database import get_db
from app.deps import get_current_user
from app.models import Category, CategoryType, Transaction, User
from app.services.budget_alerts import sync_budget_alerts
from app.schemas.transaction import (
    TransactionCreate,
    TransactionOut,
    TransactionPage,
    TransactionUpdate,
)

router = APIRouter(prefix="/transactions", tags=["transactions"])


def _to_out(txn: Transaction) -> TransactionOut:
    return TransactionOut(
        id=txn.id,
        category_id=txn.category_id,
        category_name=txn.category.name,
        type=txn.category.type,
        amount=txn.amount,
        note=txn.note,
        txn_date=txn.txn_date,
    )


def _own_category(db: Session, user: User, category_id: int) -> Category:
    category = db.scalar(
        select(Category).where(Category.id == category_id, Category.user_id == user.id)
    )
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")
    return category


def _own_transaction(db: Session, user: User, txn_id: int) -> Transaction:
    stmt = (
        select(Transaction)
        .join(Transaction.category)
        .options(contains_eager(Transaction.category))
        .where(Transaction.id == txn_id, Transaction.user_id == user.id)
    )
    txn = db.scalar(stmt)
    if txn is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    return txn


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _own_category(db, user, data.category_id)

    txn = Transaction(
        user_id=user.id,
        category_id=data.category_id,
        amount=data.amount,
        note=data.note,
        txn_date=data.txn_date,
    )
    db.add(txn)
    db.commit()
    sync_budget_alerts(db, user.id, txn.category_id, txn.txn_date)
    return _to_out(_own_transaction(db, user, txn.id))


@router.get("", response_model=TransactionPage)
def list_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: int | None = None,
    type: CategoryType | None = None,
    min_amount: Decimal | None = None,
    max_amount: Decimal | None = None,
    search: str | None = None,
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
    if min_amount is not None:
        conditions.append(Transaction.amount >= min_amount)
    if max_amount is not None:
        conditions.append(Transaction.amount <= max_amount)
    if search:
        conditions.append(Transaction.note.ilike(f"%{search}%"))

    total = db.scalar(
        select(func.count())
        .select_from(Transaction)
        .join(Transaction.category)
        .where(*conditions)
    )

    stmt = (
        select(Transaction)
        .join(Transaction.category)
        .options(contains_eager(Transaction.category))
        .where(*conditions)
        .order_by(Transaction.txn_date.desc(), Transaction.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = db.scalars(stmt).all()

    return TransactionPage(
        items=[_to_out(t) for t in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{txn_id}", response_model=TransactionOut)
def get_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return _to_out(_own_transaction(db, user, txn_id))


@router.patch("/{txn_id}", response_model=TransactionOut)
def update_transaction(
    txn_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    txn = _own_transaction(db, user, txn_id)
    old_category, old_date = txn.category_id, txn.txn_date
    changes = data.model_dump(exclude_unset=True)

    if "category_id" in changes:
        if changes["category_id"] is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "category_id cannot be null")
        _own_category(db, user, changes["category_id"])

    for field, value in changes.items():
        setattr(txn, field, value)

    db.commit()
    sync_budget_alerts(db, user.id, txn.category_id, txn.txn_date)
    if (old_category, old_date.replace(day=1)) != (txn.category_id, txn.txn_date.replace(day=1)):
        sync_budget_alerts(db, user.id, old_category, old_date)
    return _to_out(_own_transaction(db, user, txn_id))


@router.delete("/{txn_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    txn = _own_transaction(db, user, txn_id)
    category_id, txn_date = txn.category_id, txn.txn_date
    db.delete(txn)
    db.commit()
    sync_budget_alerts(db, user.id, category_id, txn_date)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

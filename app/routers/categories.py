from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Category, Transaction, User
from app.schemas.category import CategoryCreate, CategoryOut

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    stmt = select(Category).where(Category.user_id == user.id).order_by(Category.id)
    return db.scalars(stmt).all()


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    name = data.name.strip()
    exists = db.scalar(
        select(Category).where(Category.user_id == user.id, Category.name == name)
    )
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Category already exists")

    category = Category(user_id=user.id, name=name, type=data.type)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    category = db.scalar(
        select(Category).where(Category.id == category_id, Category.user_id == user.id)
    )
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")

    used = db.scalar(
        select(func.count()).select_from(Transaction).where(
            Transaction.category_id == category_id
        )
    )
    if used:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Category has transactions, delete or move them first",
        )

    db.delete(category)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

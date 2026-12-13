from sqlalchemy.orm import Session

from app.models import Category, CategoryType

DEFAULT_EXPENSE = ["Food", "Rent", "Travel", "Bills", "Shopping", "Health", "Other"]
DEFAULT_INCOME = ["Salary", "Freelance", "Other income"]


def create_default_categories(db: Session, user_id: int) -> None:
    for name in DEFAULT_EXPENSE:
        db.add(Category(user_id=user_id, name=name, type=CategoryType.expense))
    for name in DEFAULT_INCOME:
        db.add(Category(user_id=user_id, name=name, type=CategoryType.income))

"""Demo user aur sample data banata hai. Dobara chalane par demo user reset ho jata hai.

Run: python -m app.seed
"""
import math
import random
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import delete, select

from app.database import SessionLocal
from app.models import Budget, Category, Notification, Transaction, User
from app.security import hash_password
from app.services.budget_alerts import month_start, next_month, sync_budget_alerts
from app.services.defaults import create_default_categories

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "Demo@12345"

# spent / limit ka target, taaki demo mein ok, warning aur exceeded teeno dikhein
BUDGET_TARGETS = {"Food": 0.85, "Shopping": 1.15, "Travel": 0.40, "Bills": 0.60}


def build_rows(today: date) -> list[tuple[str, Decimal, str, date]]:
    rng = random.Random(42)  # fixed seed, har baar same data

    current = month_start(today)
    months = [current]
    for _ in range(2):
        months.append(month_start(months[-1] - timedelta(days=1)))
    months.reverse()

    rows = []
    for m in months:
        if m == current:
            last_day = today.day
        else:
            last_day = (next_month(m) - timedelta(days=1)).day

        def on(day: int, m=m, last_day=last_day) -> date:
            return date(m.year, m.month, min(day, last_day))

        rows.append(("Salary", Decimal("65000"), "monthly salary", on(1)))
        if rng.random() < 0.5:
            amount = Decimal(rng.randrange(8000, 15001, 500))
            rows.append(("Freelance", amount, "freelance project payment", on(rng.randint(8, 25))))

        rows.append(("Rent", Decimal("14000"), "flat rent", on(5)))
        rows.append(("Bills", Decimal(rng.randrange(900, 1800, 50)), "electricity bill", on(8)))
        rows.append(("Bills", Decimal("699"), "broadband", on(10)))
        rows.append(("Bills", Decimal("299"), "mobile recharge", on(12)))

        food_notes = ["lunch", "groceries", "dinner with friends", "chai and snacks", "swiggy order", "weekend brunch"]
        for _ in range(rng.randint(8, 11)):
            rows.append(("Food", Decimal(rng.randrange(80, 700, 10)), rng.choice(food_notes), on(rng.randint(1, last_day))))

        travel_notes = ["metro card recharge", "auto fare", "cab to station", "bus ticket", "petrol"]
        for _ in range(rng.randint(4, 6)):
            rows.append(("Travel", Decimal(rng.randrange(40, 900, 10)), rng.choice(travel_notes), on(rng.randint(1, last_day))))

        shopping_notes = ["headphones", "clothes", "shoes", "kitchen items"]
        for _ in range(rng.randint(1, 3)):
            rows.append(("Shopping", Decimal(rng.randrange(500, 3500, 50)), rng.choice(shopping_notes), on(rng.randint(1, last_day))))

        if rng.random() < 0.4:
            rows.append(("Health", Decimal(rng.randrange(200, 1500, 50)), "pharmacy", on(rng.randint(1, last_day))))

    return rows


def reset_demo_user(db) -> None:
    old = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if old is None:
        return
    for model in (Notification, Budget, Transaction, Category):
        db.execute(delete(model).where(model.user_id == old.id))
    db.delete(old)
    db.commit()


def main() -> None:
    today = date.today()
    current = month_start(today)

    with SessionLocal() as db:
        reset_demo_user(db)

        user = User(email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD))
        db.add(user)
        db.flush()
        create_default_categories(db, user.id)
        db.flush()

        cat_ids = {
            c.name: c.id
            for c in db.scalars(select(Category).where(Category.user_id == user.id))
        }

        rows = build_rows(today)
        for name, amount, note, day in rows:
            db.add(
                Transaction(
                    user_id=user.id,
                    category_id=cat_ids[name],
                    amount=amount,
                    note=note,
                    txn_date=day,
                )
            )
        db.commit()

        for name, target in BUDGET_TARGETS.items():
            spent = sum(
                (amt for cat, amt, _, day in rows if cat == name and day >= current),
                Decimal("0"),
            )
            if spent == 0:
                continue
            limit = Decimal(math.ceil(float(spent) / target / 100) * 100)
            db.add(
                Budget(
                    user_id=user.id,
                    category_id=cat_ids[name],
                    month=current,
                    limit_amount=limit,
                )
            )
        db.commit()

        # alerts generate karo, jaise asli use mein hote hain
        for name in BUDGET_TARGETS:
            sync_budget_alerts(db, user.id, cat_ids[name], current)

    print(f"demo user ready: {DEMO_EMAIL} / {DEMO_PASSWORD} ({len(rows)} transactions)")


if __name__ == "__main__":
    main()

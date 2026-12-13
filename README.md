# Expense Tracker API

[![CI](https://github.com/prdeep24/expense-tracker-api/actions/workflows/ci.yml/badge.svg)](https://github.com/prdeep24/expense-tracker-api/actions/workflows/ci.yml)

A REST API for tracking income and expenses. You can set monthly budgets per category, get alerts when spending crosses 80% and 100% of a budget, see reports, and export your data as CSV.

Built with FastAPI, SQLAlchemy 2 and PostgreSQL.

**Live demo:** https://expense-tracker-api.pardeep.org/docs

Demo login (the data resets every night):

```
email:    demo@example.com
password: Demo@12345
```

In Swagger, click **Authorize**, enter the email in the `username` field and the password, and you can try every endpoint.

## What it does

- Register and log in with JWT. Passwords are hashed with bcrypt.
- Every new user gets a set of default categories (Food, Rent, Travel, Salary and so on). You can add your own.
- Add, edit and delete transactions. List them with filters (date range, category, income or expense, amount range, text search) and pagination.
- Set a monthly budget on an expense category. The API tells you how much is spent, how much is left, and whether you are fine, close to the limit, or over it.
- Budget alerts: when a transaction takes a category to 80% of its budget, and later to 100%, a notification is created. Each alert is sent once, and it can fire again if you bring the spending back down and cross the line again.
- Reports: monthly summary with savings rate, category-wise breakdown, and a month-by-month trend.
- CSV export of your transactions, with the same filters.

## Endpoints

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Categories | `GET /categories`, `POST /categories`, `DELETE /categories/{id}` |
| Transactions | `POST /transactions`, `GET /transactions`, `GET/PATCH/DELETE /transactions/{id}` |
| Budgets | `POST /budgets`, `GET /budgets?month=`, `PATCH/DELETE /budgets/{id}` |
| Notifications | `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all` |
| Reports | `GET /reports/monthly`, `GET /reports/categories`, `GET /reports/trend?months=6` |
| Export | `GET /export/transactions.csv` |
| Health | `GET /health` |

Full interactive docs are at `/docs`.

### Example

```bash
# log in
TOKEN=$(curl -s -X POST https://expense-tracker-api.pardeep.org/auth/login \
  -d "username=demo@example.com&password=Demo@12345" \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# add an expense
curl -X POST https://expense-tracker-api.pardeep.org/transactions \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"category_id": 11, "amount": "250.50", "note": "lunch", "txn_date": "2026-12-10"}'

# this month's summary
curl https://expense-tracker-api.pardeep.org/reports/monthly \
  -H "Authorization: Bearer $TOKEN"
```

```json
{
  "month": "2026-12-01",
  "income": "65000.00",
  "expense": "25158.00",
  "net": "39842.00",
  "savings_rate": 61.3,
  "transaction_count": 23
}
```

## Run it locally

You need Python 3.12+ and Docker.

```bash
git clone git@github.com:prdeep24/expense-tracker-api.git
cd expense-tracker-api

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # then set SECRET_KEY
docker compose up -d          # PostgreSQL on localhost:5432
alembic upgrade head          # create the tables
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. To fill it with sample data: `python -m app.seed`.

## Tests

The tests run against a separate database, so your real data is never touched.

```bash
docker compose exec db psql -U expense_user -d expense_db -c "create database expense_test;"
pytest --cov=app
```

42 tests, about 96% coverage. They cover auth, filters and pagination, the budget alert rules, reports, CSV export, and checks that one user can never read or change another user's data. GitHub Actions runs the migrations on an empty database and then the tests on every push.

## Project layout

```
app/
  main.py          app setup and routers
  config.py        settings from environment
  database.py      engine and session
  security.py      password hashing, JWT
  deps.py          current-user dependency
  models/          SQLAlchemy models
  schemas/         Pydantic request and response models
  routers/         one file per area
  services/        budget alerts, reports, default categories
  seed.py          demo data
alembic/           migrations
tests/
```

## Some decisions

- **Money is `Numeric(12, 2)`**, never float, so totals do not drift.
- **Reports are computed in SQL** (`SUM` and `GROUP BY`), not by looping over rows in Python.
- **Every query filters by `user_id`**, and there are tests that try to read, edit and delete another user's records.
- **Budget flags** (`warned_80`, `warned_100`) stored on the budget row stop the same alert from being sent again on every new transaction.
- **CSV export** prefixes cells that start with `=`, `+`, `-` or `@`, so a note cannot turn into a spreadsheet formula.
- **Migrations are checked in CI** by applying them to an empty database.

## Deployment

The app runs in Docker (FastAPI and PostgreSQL via `docker-compose.prod.yml`) on my own VPS, behind Nginx with a Let's Encrypt certificate. Migrations run automatically when the container starts.

## Ideas for later

- Refresh tokens and rate limiting on login
- Email delivery for budget alerts (right now they are in-app notifications)
- Recurring transactions
- CSV import

## Detailed write-up

Architecture notes, schema and API reference: https://projects.pardeep.org

## License

Copyright (c) 2026 Pardeep Kumar. All rights reserved.

You are welcome to read and learn from this code. If you want to use, modify or distribute it, please ask first and get written permission. See [LICENSE](LICENSE) and the full policy at https://projects.pardeep.org/license. To request permission, write to hello@pardeep.org.

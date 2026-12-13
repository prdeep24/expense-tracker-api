import os

TEST_DB_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://expense_user:expense_pass@localhost:5432/expense_test",
)
# app import hone se pehle set karna zaroori hai, taaki asli DB kabhi touch na ho
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

import app.models  # noqa: E402,F401
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clean_tables():
    yield
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE users, categories, transactions, budgets, notifications "
                "RESTART IDENTITY CASCADE"
            )
        )


@pytest.fixture
def client():
    return TestClient(app)


def make_user(client, email="user@example.com", password="secret1234"):
    client.post("/auth/register", json={"email": email, "password": password})
    resp = client.post("/auth/login", data={"username": email, "password": password})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return make_user(client)


@pytest.fixture
def other_auth(client):
    return make_user(client, "other@example.com")


@pytest.fixture
def cats(client, auth):
    """Default categories ka {name: id} map."""
    resp = client.get("/categories", headers=auth)
    return {c["name"]: c["id"] for c in resp.json()}


@pytest.fixture
def add_txn(client, auth):
    def _add(category_id, amount, note="", day="2026-12-10", headers=None):
        return client.post(
            "/transactions",
            headers=headers or auth,
            json={
                "category_id": category_id,
                "amount": str(amount),
                "note": note,
                "txn_date": day,
            },
        )

    return _add

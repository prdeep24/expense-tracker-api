from datetime import date
from decimal import Decimal


def test_monthly_summary(client, auth, cats, add_txn):
    add_txn(cats["Salary"], 50000, "salary", "2026-12-01")
    add_txn(cats["Rent"], 12000, "rent", "2026-12-02")
    add_txn(cats["Food"], 1000, "food", "2026-12-03")
    add_txn(cats["Food"], 999, "november food", "2026-11-30")  # ye count nahi hona chahiye

    data = client.get("/reports/monthly?month=2026-12-01", headers=auth).json()
    assert Decimal(data["income"]) == 50000
    assert Decimal(data["expense"]) == 13000
    assert Decimal(data["net"]) == 37000
    assert data["savings_rate"] == 74.0
    assert data["transaction_count"] == 3


def test_empty_month_returns_zeros(client, auth):
    data = client.get("/reports/monthly?month=2026-01-01", headers=auth).json()
    assert Decimal(data["income"]) == 0
    assert Decimal(data["expense"]) == 0
    assert data["savings_rate"] is None
    assert data["transaction_count"] == 0


def test_category_breakdown(client, auth, cats, add_txn):
    add_txn(cats["Rent"], 12000, day="2026-12-02")
    add_txn(cats["Food"], 1000, day="2026-12-03")
    add_txn(cats["Salary"], 50000, day="2026-12-01")  # income breakdown mein nahi aani chahiye

    data = client.get("/reports/categories?month=2026-12-01", headers=auth).json()
    assert Decimal(data["total_expense"]) == 13000
    assert [i["category_name"] for i in data["items"]] == ["Rent", "Food"]
    assert data["items"][0]["percent"] == 92.3
    assert data["items"][1]["percent"] == 7.7


def test_reports_only_cover_own_data(client, auth, other_auth, cats, add_txn):
    add_txn(cats["Food"], 500, day="2026-12-03")
    data = client.get("/reports/monthly?month=2026-12-01", headers=other_auth).json()
    assert data["transaction_count"] == 0


def test_trend_has_a_point_for_every_month(client, auth, cats, add_txn):
    add_txn(cats["Food"], 400, day=date.today().isoformat())

    points = client.get("/reports/trend?months=3", headers=auth).json()
    assert len(points) == 3
    assert points[-1]["month"] == date.today().replace(day=1).isoformat()
    assert Decimal(points[-1]["expense"]) == 400
    assert Decimal(points[0]["expense"]) == 0  # khali mahina bhi row deta hai


def test_trend_months_limit(client, auth):
    assert client.get("/reports/trend?months=0", headers=auth).status_code == 422
    assert client.get("/reports/trend?months=99", headers=auth).status_code == 422


def test_csv_export(client, auth, cats, add_txn):
    add_txn(cats["Food"], "250.50", "lunch", "2026-12-10")
    add_txn(cats["Salary"], 50000, "salary", "2026-12-01")

    resp = client.get("/export/transactions.csv", headers=auth)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    assert "attachment" in resp.headers["content-disposition"]

    lines = resp.content.decode("utf-8-sig").splitlines()
    assert lines[0] == "date,category,type,amount,note"
    assert "2026-12-10,Food,expense,250.50,lunch" in lines
    assert len(lines) == 3


def test_csv_export_filters(client, auth, cats, add_txn):
    add_txn(cats["Food"], 100, "lunch", "2026-12-10")
    add_txn(cats["Salary"], 50000, "salary", "2026-12-01")

    resp = client.get("/export/transactions.csv?type=expense", headers=auth)
    lines = resp.content.decode("utf-8-sig").splitlines()
    assert len(lines) == 2


def test_csv_blocks_formula_injection(client, auth, cats, add_txn):
    add_txn(cats["Other"], 10, "=HYPERLINK(\"http://evil\")", "2026-12-13")
    resp = client.get("/export/transactions.csv", headers=auth)
    body = resp.content.decode("utf-8-sig")
    assert "'=HYPERLINK" in body


def test_csv_needs_auth(client):
    assert client.get("/export/transactions.csv").status_code == 401

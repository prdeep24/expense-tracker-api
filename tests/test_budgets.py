MONTH = "2026-12-01"


def set_budget(client, auth, category_id, limit="1000"):
    return client.post(
        "/budgets",
        headers=auth,
        json={"category_id": category_id, "month": MONTH, "limit_amount": limit},
    )


def notifications(client, auth):
    return client.get("/notifications", headers=auth).json()


def test_create_budget_shows_zero_spent(client, auth, cats):
    resp = set_budget(client, auth, cats["Food"])
    assert resp.status_code == 201
    assert resp.json()["spent"] == "0"  or resp.json()["spent"] == "0.00"
    assert resp.json()["status"] == "ok"


def test_alert_at_80_then_at_100(client, auth, cats, add_txn):
    set_budget(client, auth, cats["Food"])

    add_txn(cats["Food"], 700, day="2026-12-05")
    assert notifications(client, auth) == []

    add_txn(cats["Food"], 100, day="2026-12-06")  # 800 -> 80%
    notes = notifications(client, auth)
    assert len(notes) == 1
    assert "80%" in notes[0]["message"]

    add_txn(cats["Food"], 250, day="2026-12-07")  # 1050 -> exceeded
    notes = notifications(client, auth)
    assert len(notes) == 2
    assert "exceeded" in notes[0]["message"]


def test_same_alert_is_not_sent_twice(client, auth, cats, add_txn):
    set_budget(client, auth, cats["Food"])
    add_txn(cats["Food"], 1050, day="2026-12-05")
    add_txn(cats["Food"], 50, day="2026-12-06")
    add_txn(cats["Food"], 50, day="2026-12-07")
    assert len(notifications(client, auth)) == 1


def test_alert_comes_back_after_spending_drops(client, auth, cats, add_txn):
    set_budget(client, auth, cats["Food"])
    first = add_txn(cats["Food"], 850, day="2026-12-05").json()
    assert len(notifications(client, auth)) == 1

    client.delete(f"/transactions/{first['id']}", headers=auth)
    add_txn(cats["Food"], 850, day="2026-12-06")
    assert len(notifications(client, auth)) == 2


def test_budget_created_after_spending_checks_immediately(client, auth, cats, add_txn):
    add_txn(cats["Food"], 900, day="2026-12-05")
    resp = set_budget(client, auth, cats["Food"])
    assert resp.json()["status"] == "warning"
    assert resp.json()["percent_used"] == 90.0
    assert len(notifications(client, auth)) == 1


def test_other_months_do_not_count(client, auth, cats, add_txn):
    set_budget(client, auth, cats["Food"])
    add_txn(cats["Food"], 5000, day="2026-11-20")
    budgets = client.get(f"/budgets?month={MONTH}", headers=auth).json()
    assert budgets[0]["status"] == "ok"
    assert notifications(client, auth) == []


def test_budget_list_numbers(client, auth, cats, add_txn):
    set_budget(client, auth, cats["Food"])
    add_txn(cats["Food"], 250, day="2026-12-05")
    item = client.get(f"/budgets?month={MONTH}", headers=auth).json()[0]
    assert item["spent"] == "250.00"
    assert item["remaining"] == "750.00"
    assert item["percent_used"] == 25.0


def test_duplicate_budget_is_rejected(client, auth, cats):
    assert set_budget(client, auth, cats["Food"]).status_code == 201
    assert set_budget(client, auth, cats["Food"]).status_code == 409


def test_budget_only_for_expense_categories(client, auth, cats):
    assert set_budget(client, auth, cats["Salary"]).status_code == 422


def test_cannot_touch_someone_elses_budget(client, auth, other_auth, cats):
    budget = set_budget(client, auth, cats["Food"]).json()
    url = f"/budgets/{budget['id']}"
    assert client.patch(url, headers=other_auth, json={"limit_amount": "1"}).status_code == 404
    assert client.delete(url, headers=other_auth).status_code == 404


def test_notifications_can_be_marked_read(client, auth, cats, add_txn):
    set_budget(client, auth, cats["Food"])
    add_txn(cats["Food"], 900, day="2026-12-05")
    note = notifications(client, auth)[0]

    resp = client.post(f"/notifications/{note['id']}/read", headers=auth)
    assert resp.json()["is_read"] is True
    unread = client.get("/notifications?unread_only=true", headers=auth).json()
    assert unread == []

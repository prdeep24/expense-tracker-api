from decimal import Decimal


def test_create_transaction(client, auth, cats, add_txn):
    resp = add_txn(cats["Food"], "250.50", "lunch", "2026-12-10")
    assert resp.status_code == 201
    data = resp.json()
    assert data["category_name"] == "Food"
    assert data["type"] == "expense"
    assert Decimal(data["amount"]) == Decimal("250.50")


def test_amount_must_be_positive(client, auth, cats, add_txn):
    assert add_txn(cats["Food"], "-5").status_code == 422
    assert add_txn(cats["Food"], "0").status_code == 422


def test_requires_auth(client):
    assert client.get("/transactions").status_code == 401
    assert client.post("/transactions", json={}).status_code == 401


def test_filters(client, auth, cats, add_txn):
    add_txn(cats["Food"], 150, "lunch", "2026-12-01")
    add_txn(cats["Rent"], 12000, "december rent", "2026-12-02")
    add_txn(cats["Salary"], 50000, "december salary", "2026-12-03")

    def total(query):
        return client.get(f"/transactions?{query}", headers=auth).json()["total"]

    assert total("") == 3
    assert total("type=expense") == 2
    assert total("type=income") == 1
    assert total(f"category_id={cats['Food']}") == 1
    assert total("min_amount=1000") == 2
    assert total("max_amount=200") == 1
    assert total("search=rent") == 1
    assert total("date_from=2026-12-02") == 2
    assert total("date_to=2026-12-01") == 1


def test_newest_first_and_pagination(client, auth, cats, add_txn):
    for day in range(1, 6):
        add_txn(cats["Food"], 100, f"day {day}", f"2026-12-0{day}")

    page1 = client.get("/transactions?page=1&page_size=2", headers=auth).json()
    assert page1["total"] == 5
    assert [t["txn_date"] for t in page1["items"]] == ["2026-12-05", "2026-12-04"]

    page3 = client.get("/transactions?page=3&page_size=2", headers=auth).json()
    assert len(page3["items"]) == 1
    assert page3["items"][0]["txn_date"] == "2026-12-01"


def test_update_transaction(client, auth, cats, add_txn):
    txn = add_txn(cats["Food"], 250, "lunch").json()
    resp = client.patch(f"/transactions/{txn['id']}", headers=auth, json={"amount": "300"})
    assert resp.status_code == 200
    assert Decimal(resp.json()["amount"]) == Decimal("300")
    assert resp.json()["note"] == "lunch"  # baaki fields wahi rehni chahiye


def test_delete_transaction(client, auth, cats, add_txn):
    txn = add_txn(cats["Food"], 250).json()
    assert client.delete(f"/transactions/{txn['id']}", headers=auth).status_code == 204
    assert client.get(f"/transactions/{txn['id']}", headers=auth).status_code == 404


def test_cannot_use_someone_elses_category(client, auth, other_auth, cats, add_txn):
    resp = add_txn(cats["Food"], 100, headers=other_auth)
    assert resp.status_code == 404


def test_users_cannot_see_each_others_transactions(client, auth, other_auth, cats, add_txn):
    txn = add_txn(cats["Food"], 100).json()
    url = f"/transactions/{txn['id']}"

    assert client.get(url, headers=other_auth).status_code == 404
    assert client.patch(url, headers=other_auth, json={"amount": "1"}).status_code == 404
    assert client.delete(url, headers=other_auth).status_code == 404
    assert client.get("/transactions", headers=other_auth).json()["total"] == 0


def test_category_with_transactions_cannot_be_deleted(client, auth, cats, add_txn):
    add_txn(cats["Food"], 100)
    resp = client.delete(f"/categories/{cats['Food']}", headers=auth)
    assert resp.status_code == 409


def test_custom_category(client, auth):
    resp = client.post("/categories", headers=auth, json={"name": "Gym", "type": "expense"})
    assert resp.status_code == 201
    dup = client.post("/categories", headers=auth, json={"name": "Gym", "type": "expense"})
    assert dup.status_code == 409
    assert client.delete(f"/categories/{resp.json()['id']}", headers=auth).status_code == 204

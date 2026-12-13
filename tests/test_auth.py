def test_register_creates_user_and_default_categories(client):
    resp = client.post(
        "/auth/register", json={"email": "Pardeep@Example.com", "password": "secret1234"}
    )
    assert resp.status_code == 201
    assert resp.json()["email"] == "pardeep@example.com"

    login = client.post(
        "/auth/login", data={"username": "pardeep@example.com", "password": "secret1234"}
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    categories = client.get("/categories", headers=headers).json()
    assert len(categories) == 10
    assert {c["type"] for c in categories} == {"expense", "income"}


def test_register_same_email_twice_is_rejected(client):
    body = {"email": "a@example.com", "password": "secret1234"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409
    # capital letters se bhi bypass nahi hona chahiye
    upper = {"email": "A@EXAMPLE.com", "password": "secret1234"}
    assert client.post("/auth/register", json=upper).status_code == 409


def test_register_short_password_is_rejected(client):
    resp = client.post("/auth/register", json={"email": "a@example.com", "password": "short"})
    assert resp.status_code == 422


def test_register_invalid_email_is_rejected(client):
    resp = client.post("/auth/register", json={"email": "not-an-email", "password": "secret1234"})
    assert resp.status_code == 422


def test_login_returns_token(client):
    client.post("/auth/register", json={"email": "a@example.com", "password": "secret1234"})
    resp = client.post("/auth/login", data={"username": "a@example.com", "password": "secret1234"})
    assert resp.status_code == 200
    assert resp.json()["token_type"] == "bearer"
    assert resp.json()["access_token"]


def test_login_wrong_password(client):
    client.post("/auth/register", json={"email": "a@example.com", "password": "secret1234"})
    resp = client.post("/auth/login", data={"username": "a@example.com", "password": "wrongpass1"})
    assert resp.status_code == 401


def test_login_unknown_email(client):
    resp = client.post("/auth/login", data={"username": "ghost@example.com", "password": "secret1234"})
    assert resp.status_code == 401


def test_me_needs_token(client):
    assert client.get("/auth/me").status_code == 401
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/auth/me", headers=bad).status_code == 401


def test_me_returns_current_user(client, auth):
    resp = client.get("/auth/me", headers=auth)
    assert resp.status_code == 200
    assert resp.json()["email"] == "user@example.com"

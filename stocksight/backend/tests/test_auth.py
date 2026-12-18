import uuid

from fastapi.testclient import TestClient

from app.main import app
from app.security import hash_password, verify_password


def new_client() -> TestClient:
    return TestClient(app)


def register(client: TestClient, password: str = "correct horse battery"):
    email = f"user-{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/auth/register", json={"email": email, "password": password, "display_name": "Test User"})
    assert r.status_code == 201, r.text
    return email


def test_password_hashing_roundtrip():
    stored = hash_password("s3cret-password")
    assert stored.startswith("scrypt$")
    assert verify_password("s3cret-password", stored)
    assert not verify_password("wrong-password", stored)
    assert hash_password("same") != hash_password("same")  # salted


def test_register_sets_session_and_me_works():
    c = new_client()
    email = register(c)
    me = c.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == email
    assert "password_hash" not in me.json()


def test_me_requires_login():
    assert new_client().get("/api/auth/me").status_code == 401


def test_duplicate_email_rejected():
    c = new_client()
    email = register(c)
    r = new_client().post("/api/auth/register", json={"email": email.upper(), "password": "another pass", "display_name": "X"})
    assert r.status_code == 409


def test_register_validation():
    c = new_client()
    assert c.post("/api/auth/register", json={"email": "not-an-email", "password": "longenough", "display_name": "A"}).status_code == 422
    assert c.post("/api/auth/register", json={"email": "a@b.co", "password": "short", "display_name": "A"}).status_code == 422


def test_login_logout_flow():
    c = new_client()
    email = register(c)
    assert c.post("/api/auth/logout").status_code == 204
    assert c.get("/api/auth/me").status_code == 401

    bad = c.post("/api/auth/login", json={"email": email, "password": "wrong password"})
    assert bad.status_code == 401
    good = c.post("/api/auth/login", json={"email": email, "password": "correct horse battery"})
    assert good.status_code == 200
    assert c.get("/api/auth/me").status_code == 200


def test_login_rate_limited():
    c = new_client()
    email = register(c)
    for _ in range(8):
        c.post("/api/auth/login", json={"email": email, "password": "nope nope"})
    r = c.post("/api/auth/login", json={"email": email, "password": "correct horse battery"})
    assert r.status_code == 429


def test_change_password_and_profile():
    c = new_client()
    email = register(c)
    assert c.post("/api/auth/change-password", json={"current_password": "wrong one", "new_password": "newpassword1"}).status_code == 403
    assert c.post("/api/auth/change-password", json={"current_password": "correct horse battery", "new_password": "newpassword1"}).status_code == 204

    r = c.patch("/api/auth/me", json={"display_name": "Renamed"})
    assert r.status_code == 200 and r.json()["display_name"] == "Renamed"

    new_email = f"new-{uuid.uuid4().hex[:6]}@example.com"
    assert c.patch("/api/auth/me", json={"email": new_email}).status_code == 403
    r = c.patch("/api/auth/me", json={"email": new_email, "current_password": "newpassword1"})
    assert r.status_code == 200 and r.json()["email"] == new_email

    c2 = new_client()
    assert c2.post("/api/auth/login", json={"email": new_email, "password": "newpassword1"}).status_code == 200
    assert c2.post("/api/auth/login", json={"email": email, "password": "newpassword1"}).status_code == 401


def test_delete_account():
    c = new_client()
    email = register(c)
    assert c.request("DELETE", "/api/auth/me", json={"password": "bad password"}).status_code == 403
    assert c.request("DELETE", "/api/auth/me", json={"password": "correct horse battery"}).status_code == 204
    assert c.get("/api/auth/me").status_code == 401
    assert new_client().post("/api/auth/login", json={"email": email, "password": "correct horse battery"}).status_code == 401


def test_preferences_roundtrip_and_validation():
    c = new_client()
    assert c.get("/api/preferences").status_code == 401
    register(c)

    prefs = c.get("/api/preferences").json()
    assert prefs["theme"] == "dark"
    assert [w["id"] for w in prefs["dashboard_widgets"]] == ["market", "picks", "watchlist", "quickPredict"]

    prefs.update(theme="light", accent="#2563EB", font="inter", chart_type="line",
                 dashboard_widgets=[{"id": "watchlist", "visible": True}, {"id": "market", "visible": False}])
    saved = c.put("/api/preferences", json=prefs)
    assert saved.status_code == 200
    body = saved.json()
    assert body["accent"] == "#2563eb"
    # Missing widgets are appended so the dashboard can always show them
    assert [w["id"] for w in body["dashboard_widgets"]] == ["watchlist", "market", "picks", "quickPredict"]
    assert c.get("/api/preferences").json()["theme"] == "light"

    assert c.put("/api/preferences", json={**prefs, "accent": "red"}).status_code == 422
    assert c.put("/api/preferences", json={**prefs, "theme": "neon"}).status_code == 422


def test_watchlist_is_per_user():
    a, b = new_client(), new_client()
    register(a)
    register(b)
    assert a.post("/api/watchlist", json={"ticker": "aapl"}).json()["tickers"] == ["AAPL"]
    a.post("/api/watchlist", json={"ticker": "MSFT"})
    a.post("/api/watchlist", json={"ticker": "AAPL"})  # duplicates ignored
    assert a.get("/api/watchlist").json()["tickers"] == ["AAPL", "MSFT"]
    assert b.get("/api/watchlist").json()["tickers"] == []
    assert a.delete("/api/watchlist/aapl").json()["tickers"] == ["MSFT"]
    assert a.post("/api/watchlist", json={"ticker": "BAD TICKER!"}).status_code == 422
    assert new_client().get("/api/watchlist").status_code == 401

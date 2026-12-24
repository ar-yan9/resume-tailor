"""Accounts: sign up, sign in, sessions, throttling."""

from app.security import hash_ip


def test_signup_then_me(client):
    email = "signup-test@example.com"
    response = client.post(
        "/api/auth/signup",
        json={"email": email, "password": "long-enough-1", "name": "Aryan"},
    )
    assert response.status_code in (201, 409)
    if response.status_code == 201:
        me = client.get("/api/auth/me")
        assert me.status_code == 200
        assert me.json()["email"] == email


def test_duplicate_email_is_rejected(client):
    email = "dupe@example.com"
    first = client.post("/api/auth/signup", json={"email": email, "password": "long-enough-1"})
    assert first.status_code == 201
    second = client.post("/api/auth/signup", json={"email": email, "password": "long-enough-1"})
    assert second.status_code == 409


def test_short_password_is_rejected(client):
    response = client.post("/api/auth/signup", json={"email": "short@example.com", "password": "abc"})
    assert response.status_code == 422


def test_wrong_password_and_logout(client):
    email = "login-test@example.com"
    client.post("/api/auth/signup", json={"email": email, "password": "right-password-1"})
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401
    bad = client.post("/api/auth/login", json={"email": email, "password": "wrong-password"})
    assert bad.status_code == 401
    good = client.post("/api/auth/login", json={"email": email, "password": "right-password-1"})
    assert good.status_code == 200
    assert client.get("/api/auth/me").json()["email"] == email


def test_repeated_failures_are_throttled(client):
    email = "throttle@example.com"
    client.post("/api/auth/signup", json={"email": email, "password": "right-password-1"})
    client.post("/api/auth/logout")
    statuses = [
        client.post("/api/auth/login", json={"email": email, "password": "nope"}).status_code
        for _ in range(12)
    ]
    assert 429 in statuses


def test_ip_hash_is_not_the_ip():
    hashed = hash_ip("203.0.113.9")
    assert "203.0.113.9" not in hashed
    assert len(hashed) == 24
    assert hash_ip("203.0.113.9") == hashed
    assert hash_ip("203.0.113.10") != hashed

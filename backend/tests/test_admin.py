"""The owner view exists for one account and is invisible to everyone else."""


def test_ordinary_user_gets_404(admin_client, client):
    admin_client.post("/api/auth/logout")
    client.post("/api/auth/signup", json={"email": "not-owner@example.com", "password": "long-enough-1"})
    response = client.get("/api/admin/overview")
    assert response.status_code == 404


def test_signed_out_gets_401(client):
    client.post("/api/auth/logout")
    assert client.get("/api/admin/overview").status_code == 401


def test_owner_sees_users_with_hashed_ips(admin_client, full_profile):
    overview = admin_client.get("/api/admin/overview")
    assert overview.status_code == 200
    body = overview.json()
    assert body["totals"]["users"] >= 1
    assert any(row["email"] == "owner@example.com" for row in body["users"])
    for row in body["users"]:
        if row["last_ip_hash"]:
            assert len(row["last_ip_hash"]) == 24
            assert "." not in row["last_ip_hash"]

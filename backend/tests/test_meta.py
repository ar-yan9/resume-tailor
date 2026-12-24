def test_meta_publishes_the_rubric(client):
    body = client.get("/api/meta").json()
    assert body["threshold"] == 95
    assert len(body["rubric"]) == 10
    assert sum(item["max_score"] for item in body["rubric"]) == 100.0
    assert "privacy" in body
    assert "IP" in body["privacy"]


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"

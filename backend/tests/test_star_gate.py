"""The star gate is gone: nothing is locked behind a star any more.

The UI asks once, with a dismissible card after the first download, and that
card never blocks anything.
"""

import pytest

from app.services import stargate


@pytest.fixture
def github(monkeypatch):
    state = {"stars": 5}

    def fake(repo=None):
        if isinstance(state["stars"], Exception):
            raise state["stars"]
        return state["stars"]

    monkeypatch.setattr(stargate, "current_stars", fake)
    return state


def _profile(client, full_profile):
    assert client.put("/api/profile", json=full_profile).status_code == 200


def _application(client, strong_jd):
    return client.post(
        "/api/applications", json={"company": "Acme", "role_title": "Backend", "jd_text": strong_jd}
    ).json()


def test_requires_gate_is_always_false():
    from app.models import User

    for role in ("user", "admin"):
        user = User(email="x@example.com", password_hash="x", role=role)
        user.builds_used = 9
        user.exports_used = 9
        assert stargate.requires_gate(user) is False


def test_many_builds_and_downloads_are_never_blocked(user_client, full_profile, strong_jd, github):
    _profile(user_client, full_profile)
    application = _application(user_client, strong_jd)

    for _ in range(3):
        build = user_client.post("/api/build", json={"application_id": application["id"]})
        assert build.status_code == 200
        document = build.json()["document"]
        for fmt in ("pdf", "docx", "txt"):
            response = user_client.post(
                f"/api/export/{fmt}", json={"document": document, "application_id": application["id"]}
            )
            assert response.status_code == 200, (fmt, response.text)


def test_star_count_is_still_reported(user_client, github):
    state = user_client.get("/api/meta/star-gate").json()
    assert state["required"] is False
    assert state["repo"]


def test_star_check_still_answers_when_github_is_down(user_client, github):
    github["stars"] = stargate.StarUnavailable("down")
    response = user_client.post("/api/meta/star-gate/check")
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "github_unavailable"

"""The star gate: first run free, then one honest check of the star count."""

import pytest

from app.services import stargate


@pytest.fixture
def github(monkeypatch):
    """A controllable star count, so no test touches the network."""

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


def test_first_resume_is_free_including_every_download(user_client, full_profile, strong_jd, github):
    _profile(user_client, full_profile)
    application = _application(user_client, strong_jd)

    build = user_client.post("/api/build", json={"application_id": application["id"]})
    assert build.status_code == 200
    document = build.json()["document"]

    for fmt in ("pdf", "docx", "txt"):
        response = user_client.post(
            f"/api/export/{fmt}", json={"document": document, "application_id": application["id"]}
        )
        assert response.status_code == 200, fmt

    blocked = user_client.post("/api/build", json={"application_id": application["id"]})
    assert blocked.status_code == 403
    detail = blocked.json()["detail"]
    assert detail["code"] == "star_gate"
    assert detail["repo"]
    assert detail["baseline"] == 5


def test_check_fails_while_the_count_has_not_moved(user_client, full_profile, strong_jd, github):
    _profile(user_client, full_profile)
    application = _application(user_client, strong_jd)
    document = user_client.post("/api/build", json={"application_id": application["id"]}).json()["document"]
    user_client.post("/api/export/pdf", json={"document": document, "application_id": application["id"]})
    # The next build is what shows the popup, so it is where the baseline is taken.
    assert user_client.post("/api/build", json={"application_id": application["id"]}).status_code == 403

    check = user_client.post("/api/meta/star-gate/check")
    assert check.status_code == 200
    body = check.json()
    assert body["passed"] is False
    assert body["current"] == 5
    assert "not who starred" in body["note"]

    still_blocked = user_client.post("/api/build", json={"application_id": application["id"]})
    assert still_blocked.status_code == 403


def test_check_passes_when_the_count_goes_up(user_client, full_profile, strong_jd, github):
    _profile(user_client, full_profile)
    application = _application(user_client, strong_jd)
    document = user_client.post("/api/build", json={"application_id": application["id"]}).json()["document"]
    user_client.post("/api/export/pdf", json={"document": document, "application_id": application["id"]})
    assert user_client.post("/api/build", json={"application_id": application["id"]}).status_code == 403

    github["stars"] = 6
    check = user_client.post("/api/meta/star-gate/check")
    assert check.status_code == 200
    assert check.json()["passed"] is True

    unlocked = user_client.post("/api/build", json={"application_id": application["id"]})
    assert unlocked.status_code == 200


def test_github_failure_says_still_checking_and_keeps_the_app_working(
    user_client, full_profile, strong_jd, github
):
    _profile(user_client, full_profile)
    application = _application(user_client, strong_jd)
    document = user_client.post("/api/build", json={"application_id": application["id"]}).json()["document"]
    user_client.post("/api/export/pdf", json={"document": document, "application_id": application["id"]})
    assert user_client.post("/api/build", json={"application_id": application["id"]}).status_code == 403

    github["stars"] = stargate.StarUnavailable("down")
    check = user_client.post("/api/meta/star-gate/check")
    assert check.status_code == 503
    assert check.json()["detail"]["code"] == "github_unavailable"
    assert "Still checking" in check.json()["detail"]["message"]

    # Everything that does not need GitHub keeps working.
    assert user_client.get("/api/profile").status_code == 200
    assert user_client.get("/api/meta").status_code == 200


def test_state_endpoint_reports_the_baseline(user_client, full_profile, github):
    _profile(user_client, full_profile)
    state = user_client.get("/api/meta/star-gate").json()
    assert state["repo"]
    assert state["baseline"] == 5
    assert state["unlocked"] is False
    assert "not who starred" in state["note"]


def test_admin_is_exempt(admin_client, full_profile, strong_jd, github):
    admin_client.put("/api/profile", json=full_profile)
    application = admin_client.post(
        "/api/applications", json={"company": "Acme", "role_title": "Backend", "jd_text": strong_jd}
    ).json()
    for _ in range(4):
        assert admin_client.post("/api/build", json={"application_id": application["id"]}).status_code == 200

"""GitHub import runs against a stubbed transport, not the live API."""

import httpx
import pytest

from app.services.github_import import GitHubImportError, import_repo, parse_repo_reference


def test_reference_parsing():
    assert parse_repo_reference("https://github.com/ar-yan9/resume-tailor") == ("ar-yan9", "resume-tailor")
    assert parse_repo_reference("ar-yan9/resume-tailor") == ("ar-yan9", "resume-tailor")
    with pytest.raises(GitHubImportError):
        parse_repo_reference("not a repo")


def _client(status: int = 200) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        if status != 200:
            return httpx.Response(status, json={"message": "nope"})
        if request.url.path.endswith("/languages"):
            return httpx.Response(200, json={"Python": 12000, "TypeScript": 4000})
        return httpx.Response(
            200,
            json={
                "name": "resume-tailor",
                "description": "Tailor a resume to a job description",
                "html_url": "https://github.com/ar-yan9/resume-tailor",
                "homepage": "",
                "topics": ["fastapi", "resume"],
                "stargazers_count": 7,
            },
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_import_builds_a_draft():
    draft = import_repo("ar-yan9/resume-tailor", client=_client())
    assert draft["name"] == "Resume Tailor"
    assert draft["stack"][:2] == ["Python", "TypeScript"]
    assert draft["stars"] == 7
    assert draft["bullets"]
    assert draft["warnings"]


def test_missing_repo_is_explained():
    with pytest.raises(GitHubImportError) as excinfo:
        import_repo("ar-yan9/nope", client=_client(404))
    assert "not found" in str(excinfo.value).lower()

"""Turn a GitHub repository into resume project material."""

from __future__ import annotations

import re

import httpx

GITHUB_API = "https://api.github.com"


class GitHubImportError(Exception):
    """Raised with a message that is safe to show the user."""


def parse_repo_reference(value: str) -> tuple[str, str]:
    raw = value.strip()
    if not raw:
        raise GitHubImportError("Paste a GitHub repository link or owner/repo")
    match = re.search(r"github\.com[/:]([A-Za-z0-9._\-]+)/([A-Za-z0-9._\-]+)", raw)
    if match:
        return match.group(1), match.group(2).removesuffix(".git")
    if re.fullmatch(r"[A-Za-z0-9._\-]+/[A-Za-z0-9._\-]+", raw):
        owner, repo = raw.split("/", 1)
        return owner, repo
    raise GitHubImportError("That does not look like a GitHub repository link")


def _humanise(name: str) -> str:
    return re.sub(r"[-_]+", " ", name).strip().title()


def _bullets(repo: dict, languages: dict, topics: list[str]) -> list[str]:
    bullets: list[str] = []
    description = (repo.get("description") or "").strip()
    stack = list(languages.keys())[:4] or topics[:4]
    stack_text = ", ".join(stack)
    if description:
        bullets.append(f"Built {_humanise(repo.get('name', 'the project'))}: {description.rstrip('.')}.")
    else:
        bullets.append(f"Built {_humanise(repo.get('name', 'the project'))} as a working application.")
    if stack_text:
        bullets.append(f"Implemented it in {stack_text}.")
    if repo.get("homepage"):
        bullets.append(f"Deployed a live version at {repo['homepage']}.")
    if repo.get("topics"):
        bullets.append("Covers " + ", ".join(repo["topics"][:5]).replace("-", " ") + ".")
    return bullets


def import_repo(reference: str, client: httpx.Client | None = None) -> dict:
    owner, repo_name = parse_repo_reference(reference)
    url = f"{GITHUB_API}/repos/{owner}/{repo_name}"
    warnings: list[str] = []
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "resume-tailor"}

    def _get(client_: httpx.Client, path: str) -> httpx.Response:
        return client_.get(path, headers=headers, timeout=8.0)

    try:
        if client is None:
            with httpx.Client() as local_client:
                repo_resp = _get(local_client, url)
                if repo_resp.status_code == 404:
                    raise GitHubImportError("That repository was not found. Check the link or whether it is private.")
                if repo_resp.status_code == 403:
                    raise GitHubImportError("GitHub is rate limiting this server right now. Try again in a few minutes.")
                if repo_resp.status_code >= 400:
                    raise GitHubImportError(f"GitHub answered with status {repo_resp.status_code}.")
                repo = repo_resp.json()
                lang_resp = _get(local_client, f"{url}/languages")
                languages = lang_resp.json() if lang_resp.status_code == 200 else {}
                topics = repo.get("topics") or []
                stars = int(repo.get("stargazers_count") or 0)
        else:
            repo_resp = _get(client, url)
            if repo_resp.status_code == 404:
                raise GitHubImportError("That repository was not found. Check the link or whether it is private.")
            if repo_resp.status_code == 403:
                raise GitHubImportError("GitHub is rate limiting this server right now. Try again in a few minutes.")
            if repo_resp.status_code >= 400:
                raise GitHubImportError(f"GitHub answered with status {repo_resp.status_code}.")
            repo = repo_resp.json()
            lang_resp = _get(client, f"{url}/languages")
            languages = lang_resp.json() if lang_resp.status_code == 200 else {}
            topics = repo.get("topics") or []
            stars = int(repo.get("stargazers_count") or 0)
    except httpx.HTTPError as exc:
        raise GitHubImportError("Could not reach GitHub. Check the connection and try again.") from exc

    if not languages:
        warnings.append("No language breakdown was available for this repository.")
    if not (repo.get("description") or "").strip():
        warnings.append("This repository has no description, so the bullets are generic. Write your own.")
    warnings.append("Check every line before saving: these bullets come from the repository, not from what you actually did.")

    return {
        "name": _humanise(repo.get("name", repo_name)),
        "description": (repo.get("description") or "").strip(),
        "link": repo.get("html_url") or f"https://github.com/{owner}/{repo_name}",
        "stack": list(languages.keys())[:6],
        "bullets": _bullets(repo, languages, topics),
        "stars": stars,
        "warnings": warnings,
    }

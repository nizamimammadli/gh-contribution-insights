"""Collectors that convert GitHub API payloads into report models."""

from __future__ import annotations

import re

from .client import GitHubClient
from .models import Profile, RepositorySummary


_LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


def collect_profile(client: GitHubClient, login: str) -> Profile:
    """Fetch a public GitHub profile after locally validating its login."""
    if not _LOGIN.fullmatch(login):
        raise ValueError(f"Invalid GitHub login: {login!r}")
    return Profile.from_api(client.get(f"users/{login}").data)


def collect_repositories(client: GitHubClient, login: str, *, include_forks: bool = False) -> tuple[RepositorySummary, ...]:
    """Collect owned public repositories, highest-starred first."""
    if not _LOGIN.fullmatch(login):
        raise ValueError(f"Invalid GitHub login: {login!r}")
    values = []
    for repo in client.paginate(f"users/{login}/repos", {"type": "owner", "sort": "updated"}, limit=1000):
        if repo["fork"] and not include_forks:
            continue
        values.append(RepositorySummary(repo["name"], repo["html_url"], repo["stargazers_count"], repo["forks_count"], repo["fork"]))
    return tuple(sorted(values, key=lambda item: (-item.stars, item.name.casefold())))

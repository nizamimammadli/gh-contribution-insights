"""Collectors that convert GitHub API payloads into report models."""

from __future__ import annotations

import re

from .client import GitHubClient
from .models import Profile


_LOGIN = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


def collect_profile(client: GitHubClient, login: str) -> Profile:
    """Fetch a public GitHub profile after locally validating its login."""
    if not _LOGIN.fullmatch(login):
        raise ValueError(f"Invalid GitHub login: {login!r}")
    return Profile.from_api(client.get(f"users/{login}").data)

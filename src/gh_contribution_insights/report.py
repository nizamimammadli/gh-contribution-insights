"""High-level contribution report construction."""

from __future__ import annotations

from .client import GitHubClient
from .collectors import collect_activity, collect_profile, collect_repositories
from .models import Report


def build_report(login: str, *, client: GitHubClient | None = None, include_forks: bool = False) -> Report:
    """Build a complete public contribution report for ``login``."""
    api = client or GitHubClient()
    return Report(
        profile=collect_profile(api, login),
        repositories=collect_repositories(api, login, include_forks=include_forks),
        activity=collect_activity(api, login),
    )

"""Typed values shared by collectors and report renderers."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Profile:
    login: str
    name: str | None
    url: str
    public_repos: int
    followers: int

    @classmethod
    def from_api(cls, value: dict[str, Any]) -> "Profile":
        return cls(value["login"], value.get("name"), value["html_url"], value["public_repos"], value["followers"])


@dataclass(frozen=True)
class RepositorySummary:
    name: str
    url: str
    stars: int
    forks: int
    is_fork: bool


@dataclass(frozen=True)
class ActivitySummary:
    merged_pull_requests: int = 0
    opened_issues: int = 0
    closed_issues: int = 0


@dataclass(frozen=True)
class Report:
    profile: Profile
    repositories: tuple[RepositorySummary, ...] = field(default_factory=tuple)
    activity: ActivitySummary = field(default_factory=ActivitySummary)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

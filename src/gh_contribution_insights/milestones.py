"""Transparent, configurable progress calculations."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Report


@dataclass(frozen=True)
class MilestoneProgress:
    name: str
    current: int
    target: int

    @property
    def remaining(self) -> int:
        return max(0, self.target - self.current)

    @property
    def complete(self) -> bool:
        return self.current >= self.target


def calculate_milestones(report: Report, *, merged_pr_target: int = 16, star_target: int = 16) -> tuple[MilestoneProgress, ...]:
    """Calculate generic contribution milestones with caller-visible targets."""
    if merged_pr_target <= 0 or star_target <= 0:
        raise ValueError("milestone targets must be positive")
    highest_stars = max((repo.stars for repo in report.repositories), default=0)
    return (
        MilestoneProgress("Merged pull requests", report.activity.merged_pull_requests, merged_pr_target),
        MilestoneProgress("Stars on one repository", highest_stars, star_target),
    )

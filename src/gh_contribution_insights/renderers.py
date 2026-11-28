"""Output formats for contribution reports."""

from __future__ import annotations

import json

from .models import Report


def render_json(report: Report, *, pretty: bool = True) -> str:
    """Render a stable UTF-8-friendly JSON document."""
    options = {"ensure_ascii": False, "sort_keys": True}
    if pretty:
        options["indent"] = 2
    else:
        options["separators"] = (",", ":")
    return json.dumps(report.to_dict(), **options)


def render_markdown(report: Report) -> str:
    """Render a human-readable Markdown summary."""
    profile = report.profile
    lines = [
        f"# GitHub contribution report: {profile.login}", "",
        f"Profile: [{profile.name or profile.login}]({profile.url})", "",
        f"- Public repositories: {profile.public_repos}",
        f"- Followers: {profile.followers}",
        f"- Public merged pull requests: {report.activity.merged_pull_requests}",
        f"- Public issues opened: {report.activity.opened_issues}",
        f"- Public issues closed: {report.activity.closed_issues}", "",
        "## Owned repositories", "",
    ]
    if not report.repositories:
        lines.append("No owned public repositories found.")
    else:
        lines.extend(["| Repository | Stars | Forks |", "|---|---:|---:|"])
        for repo in report.repositories:
            safe_name = repo.name.replace("|", "\\|")
            lines.append(f"| [{safe_name}]({repo.url}) | {repo.stars} | {repo.forks} |")
    return "\n".join(lines) + "\n"

"""Bounded public repository health, release and workflow snapshots."""

from collections import Counter
from datetime import datetime
import re
from statistics import median

from .client import GitHubAPIError, GitHubClient


def _timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _release_summary(releases):
    published = [
        release for release in releases
        if release.get("draft") is False and _timestamp(release.get("published_at")) is not None
    ]
    published.sort(key=lambda release: _timestamp(release["published_at"]), reverse=True)
    stable = [release for release in published if release.get("prerelease") is False]
    return {
        "records_sampled": len(releases),
        "published_in_sample": len(published),
        "latest_published_at": published[0]["published_at"] if published else None,
        "latest_stable_published_at": stable[0]["published_at"] if stable else None,
    }


def _workflow_summary(runs):
    completed = [run for run in runs if run.get("status") == "completed"]
    conclusions = Counter(run.get("conclusion") or "unknown" for run in completed)
    durations = []
    for run in completed:
        start = _timestamp(run.get("run_started_at"))
        end = _timestamp(run.get("updated_at"))
        if start is not None and end is not None and end >= start:
            durations.append((end - start).total_seconds())
    return {
        "runs_sampled": len(runs),
        "completed_runs": len(completed),
        "conclusions": dict(conclusions),
        "duration_samples": len(durations),
        "approximate_median_elapsed_seconds": median(durations) if durations else None,
    }


def _record_list(data, endpoint):
    if not isinstance(data, list) or any(not isinstance(record, dict) for record in data):
        raise GitHubAPIError(f"Unexpected GitHub response from {endpoint}.")
    return data


def build_repository_health(repository: str, *, client: GitHubClient | None = None, limit: int = 30) -> dict:
    """Summarize one public repository with up to one page per sample."""
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/[A-Za-z0-9_.-]{1,100}", repository):
        raise ValueError("Repository must be in OWNER/REPO form.")
    if repository.rsplit("/", 1)[1] in {".", ".."}:
        raise ValueError("Repository must be in OWNER/REPO form.")
    if not 1 <= limit <= 100:
        raise ValueError("Repository sample size must be between 1 and 100.")

    api = client if client is not None else GitHubClient(token="")
    path = f"repos/{repository}"
    details = api.get(path).data
    if not isinstance(details, dict):
        raise GitHubAPIError("Unexpected GitHub repository response.")
    if details.get("visibility") != "public" or details.get("private") is not False:
        raise GitHubAPIError("Repository health reports require a public repository.")

    params = {"per_page": limit}
    releases = _record_list(api.get(f"{path}/releases", params).data, "releases")[:limit]
    actions = api.get(f"{path}/actions/runs", params).data
    runs = _record_list(actions.get("workflow_runs") if isinstance(actions, dict) else None, "Actions")[:limit]
    return {
        "schema_version": 1,
        "sample_limit": limit,
        "repository": {
            key: details.get(key) for key in
            ("full_name", "archived", "disabled", "pushed_at", "stargazers_count", "forks_count")
        },
        "releases": _release_summary(releases),
        "actions": _workflow_summary(runs),
    }

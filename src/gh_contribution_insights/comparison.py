"""Compare two locally saved gh-insights JSON reports."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys


def _snapshot_metadata(report):
    if "schema_version" not in report:
        return None
    if type(report["schema_version"]) is not int or report["schema_version"] != 1:
        raise ValueError("Unsupported profile snapshot schema version.")
    if report["report_type"] != "public-profile":
        raise ValueError("Expected a public profile snapshot.")
    timestamp = datetime.fromisoformat(report["captured_at"].replace("Z", "+00:00"))
    include_forks = report["settings"]["include_forks"]
    if timestamp.tzinfo is None or type(include_forks) is not bool:
        raise ValueError("Profile snapshot has invalid capture time or settings.")
    return timestamp, include_forks


def compare_reports(before: dict, after: dict) -> dict:
    """Return signed changes in counters and repository membership."""
    try:
        left = before["profile"]["login"]
        right = after["profile"]["login"]
        if not isinstance(left, str) or not isinstance(right, str) or not left or left.casefold() != right.casefold():
            raise ValueError("Both reports must describe the same GitHub login.")
        old_metadata, new_metadata = _snapshot_metadata(before), _snapshot_metadata(after)
        if old_metadata and new_metadata:
            if old_metadata[1] != new_metadata[1]:
                raise ValueError("Both snapshots must use the same fork setting.")
            if old_metadata[0] > new_metadata[0]:
                raise ValueError("Pass the older snapshot first.")

        def counters(old, new, keys):
            changes = {}
            for key in keys:
                if any(type(value[key]) is not int or value[key] < 0 for value in (old, new)):
                    raise ValueError(f"Invalid counter: {key}")
                changes[key] = new[key] - old[key]
            return changes

        def repositories(report):
            result = {}
            for repo in report["repositories"]:
                name = repo["name"].casefold()
                if name in result:
                    raise ValueError("A repository name appears more than once.")
                result[name] = repo
            return result

        old = repositories(before)
        new = repositories(after)
        changed = {}
        for name in sorted(old.keys() & new.keys()):
            delta = counters(old[name], new[name], ("stars", "forks"))
            if any(delta.values()):
                changed[new[name]["name"]] = delta
        result = {
            "login": right,
            "profile": counters(before["profile"], after["profile"], ("public_repos", "followers")),
            "activity": counters(before["activity"], after["activity"],
                                 ("merged_pull_requests", "opened_issues", "closed_issues")),
            "repositories": {
                "added": [new[name]["name"] for name in sorted(new.keys() - old.keys())],
                "removed": [old[name]["name"] for name in sorted(old.keys() - new.keys())],
                "changed": changed,
            },
        }
        if old_metadata and new_metadata:
            result["period"] = {"before": before["captured_at"], "after": after["captured_at"]}
        return result
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError("Expected two gh-insights profile JSON reports.") from error


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="older profile report")
    parser.add_argument("after", type=Path, help="newer profile report")
    args = parser.parse_args(argv)
    try:
        with args.before.open(encoding="utf-8-sig") as before, args.after.open(encoding="utf-8-sig") as after:
            comparison = compare_reports(json.load(before), json.load(after))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(comparison, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

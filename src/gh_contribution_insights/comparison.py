"""Compare two locally saved gh-insights JSON reports."""

from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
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


def compare_series(reports: list[dict], *, since: date | None = None, until: date | None = None) -> dict:
    """Compare adjacent versioned snapshots in an inclusive UTC date window."""
    if since is not None and until is not None and since > until:
        raise ValueError("--since must be on or before --until.")
    selected = []
    for report in reports:
        try:
            metadata = _snapshot_metadata(report)
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError("Malformed profile snapshot.") from error
        if metadata is None:
            raise ValueError("Trend comparisons require versioned profile snapshots.")
        try:
            timestamp = metadata[0].astimezone(timezone.utc)
        except OverflowError as error:
            raise ValueError("Profile snapshot capture time is outside the supported UTC range.") from error
        captured = timestamp.date()
        if (since is None or captured >= since) and (until is None or captured <= until):
            selected.append((timestamp, report))
    selected.sort(key=lambda item: item[0])
    if len(selected) < 2:
        raise ValueError("The selected window needs at least two snapshots.")
    periods = []
    for (start, before), (end, after) in zip(selected, selected[1:]):
        if start == end:
            raise ValueError("Trend snapshots must have distinct capture times.")
        comparison = compare_reports(before, after)
        periods.append({key: value for key, value in comparison.items() if key != "login"})
    return {
        "schema_version": 1,
        "report_type": "public-profile-trend",
        "login": selected[-1][1]["profile"]["login"],
        "snapshots": len(selected),
        "periods": periods,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="older profile report")
    parser.add_argument("after", type=Path, help="newer profile report")
    parser.add_argument("extra", type=Path, nargs="*", help="additional versioned snapshots for a chronological trend")
    parser.add_argument("--since", type=date.fromisoformat, help="first UTC capture date to include (YYYY-MM-DD)")
    parser.add_argument("--until", type=date.fromisoformat, help="last UTC capture date to include (YYYY-MM-DD)")
    args = parser.parse_intermixed_args(argv)
    try:
        reports = []
        for path in (args.before, args.after, *args.extra):
            with path.open(encoding="utf-8-sig") as source:
                reports.append(json.load(source))
        if args.extra or args.since is not None or args.until is not None:
            comparison = compare_series(reports, since=args.since, until=args.until)
        else:
            comparison = compare_reports(*reports)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(comparison, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

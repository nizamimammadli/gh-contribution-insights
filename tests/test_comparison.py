from datetime import date
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from gh_contribution_insights.comparison import compare_reports, compare_series, main
from gh_contribution_insights.models import ActivitySummary, Profile, Report, RepositorySummary


def snapshot(login, followers, merged, repos):
    return Report(Profile(login, None, "", len(repos), followers), tuple(
        RepositorySummary(name, "", stars, 0, False) for name, stars in repos
    ), ActivitySummary(merged)).to_dict()


def timed_snapshot(timestamp, count, *, login="mona", include_forks=False):
    return {**snapshot(login, 0, count, []), "schema_version": 1,
            "report_type": "public-profile", "captured_at": timestamp,
            "settings": {"include_forks": include_forks}}


class ComparisonTests(unittest.TestCase):
    def test_trend_orders_captures_and_filters_by_inclusive_utc_dates(self):
        first = timed_snapshot("2026-03-01T00:30:00+02:00", 2)
        second = timed_snapshot("2026-03-01T12:00:00Z", 5)
        third = timed_snapshot("2026-03-02T00:00:00Z", 9)
        result = compare_series([third, first, second], since=date(2026, 3, 1), until=date(2026, 3, 2))
        self.assertEqual(result["snapshots"], 2)
        self.assertEqual(result["periods"][0]["activity"]["merged_pull_requests"], 4)
        self.assertEqual(result["periods"][0]["period"]["before"], second["captured_at"])

    def test_rejects_duplicate_captures_and_mixed_scope(self):
        first = timed_snapshot("2026-03-01T00:00:00Z", 2)
        with self.assertRaisesRegex(ValueError, "distinct capture times"):
            compare_series([first, timed_snapshot("2026-02-28T19:00:00-05:00", 3)])
        with self.assertRaisesRegex(ValueError, "same fork setting"):
            compare_series([first, timed_snapshot("2026-03-02T00:00:00Z", 3, include_forks=True)])
        with self.assertRaisesRegex(ValueError, "require versioned"):
            compare_series([first, snapshot("mona", 0, 0, [])])
        with self.assertRaisesRegex(ValueError, "supported UTC range"):
            compare_series([first, timed_snapshot("0001-01-01T00:00:00+01:00", 3)])

    def test_cli_trend_accepts_options_between_paths(self):
        with TemporaryDirectory() as directory:
            paths = [Path(directory, f"{day}.json") for day in (1, 2, 3)]
            for day, path in enumerate(paths, start=1):
                path.write_text(json.dumps(timed_snapshot(f"2026-03-0{day}T00:00:00Z", day)), encoding="utf-8")
            output = io.StringIO()
            with patch("sys.stdout", output):
                self.assertEqual(main([str(paths[2]), "--since", "2026-03-02", str(paths[0]), str(paths[1])]), 0)
            self.assertEqual(json.loads(output.getvalue())["snapshots"], 2)

    def test_versioned_snapshots_check_period_and_fork_setting(self):
        before = {**snapshot("mona", 0, 0, []), "schema_version": 1,
                  "report_type": "public-profile", "captured_at": "2026-01-01T00:00:00+00:00",
                  "settings": {"include_forks": False}}
        after = {**before, "captured_at": "2026-01-02T00:00:00Z"}
        self.assertEqual(compare_reports(before, after)["period"]["after"], after["captured_at"])
        with self.assertRaisesRegex(ValueError, "older snapshot first"):
            compare_reports(after, before)
        with self.assertRaisesRegex(ValueError, "same fork setting"):
            compare_reports(before, {**after, "settings": {"include_forks": True}})
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            compare_reports(before, {**after, "schema_version": 2})

    def test_compares_phase_two_reports_and_matches_case_insensitively(self):
        before = snapshot("Mona", 5, 1, [("Removed", 0), ("Same", 12)])
        after = snapshot("mona", 3, 4, [("Added", 0), ("same", 13)])
        result = compare_reports(before, after)
        self.assertEqual(result["profile"]["followers"], -2)
        self.assertEqual(result["activity"]["merged_pull_requests"], 3)
        self.assertEqual(result["repositories"], {
            "added": ["Added"], "removed": ["Removed"], "changed": {"same": {"stars": 1, "forks": 0}},
        })

    def test_rejects_different_logins_and_invalid_report(self):
        before = snapshot("mona", 0, 0, [])
        with self.assertRaisesRegex(ValueError, "same GitHub login"):
            compare_reports(before, snapshot("other", 0, 0, []))
        with self.assertRaisesRegex(ValueError, "profile JSON reports"):
            compare_reports(before, {})

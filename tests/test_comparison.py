import unittest

from gh_contribution_insights.comparison import compare_reports
from gh_contribution_insights.models import ActivitySummary, Profile, Report, RepositorySummary


def snapshot(login, followers, merged, repos):
    return Report(Profile(login, None, "", len(repos), followers), tuple(
        RepositorySummary(name, "", stars, 0, False) for name, stars in repos
    ), ActivitySummary(merged)).to_dict()


class ComparisonTests(unittest.TestCase):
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

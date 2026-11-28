import unittest

from gh_contribution_insights.comparison import compare_reports
from gh_contribution_insights.models import ActivitySummary, Profile, Report, RepositorySummary


def snapshot(login, followers, merged, repos):
    return Report(Profile(login, None, "", len(repos), followers), tuple(
        RepositorySummary(name, "", stars, 0, False) for name, stars in repos
    ), ActivitySummary(merged)).to_dict()


class ComparisonTests(unittest.TestCase):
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

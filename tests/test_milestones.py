import unittest

from gh_contribution_insights.milestones import MilestoneProgress, calculate_milestones
from gh_contribution_insights.models import ActivitySummary, Profile, Report, RepositorySummary


class MilestoneTests(unittest.TestCase):
    def test_progress_never_reports_negative_remaining(self):
        self.assertEqual(MilestoneProgress("x", 20, 16).remaining, 0)
        self.assertTrue(MilestoneProgress("x", 20, 16).complete)

    def test_calculates_from_report(self):
        report = Report(Profile("x", None, "u", 1, 0), (RepositorySummary("r", "u", 7, 0, False),), ActivitySummary(4))
        values = calculate_milestones(report)
        self.assertEqual([(v.current, v.remaining) for v in values], [(4, 12), (7, 9)])

    def test_rejects_non_positive_targets(self):
        report = Report(Profile("x", None, "u", 0, 0))
        with self.assertRaises(ValueError):
            calculate_milestones(report, star_target=0)

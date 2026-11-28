import unittest
from unittest.mock import Mock, patch

from gh_contribution_insights.models import ActivitySummary, Profile
from gh_contribution_insights.report import build_report


class ReportBuilderTests(unittest.TestCase):
    @patch("gh_contribution_insights.report.collect_activity", return_value=ActivitySummary(3, 2, 1))
    @patch("gh_contribution_insights.report.collect_repositories", return_value=())
    @patch("gh_contribution_insights.report.collect_profile", return_value=Profile("octocat", None, "url", 0, 0))
    def test_build_report_composes_collectors(self, profile, repos, activity):
        client = Mock()
        report = build_report("octocat", client=client, include_forks=True)
        self.assertEqual(report.activity.merged_pull_requests, 3)
        profile.assert_called_once_with(client, "octocat")
        repos.assert_called_once_with(client, "octocat", include_forks=True)
        activity.assert_called_once_with(client, "octocat")

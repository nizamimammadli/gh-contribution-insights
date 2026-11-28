import unittest
from unittest.mock import Mock

from gh_contribution_insights.client import APIResponse, GitHubAPIError
from gh_contribution_insights.collectors import collect_activity, collect_profile, collect_repositories


class CollectorTests(unittest.TestCase):
    def test_collect_profile(self):
        client = Mock()
        client.get.return_value = APIResponse({
            "login": "octocat", "name": "Mona", "html_url": "https://github.com/octocat",
            "public_repos": 8, "followers": 10,
        }, 200, {})
        self.assertEqual(collect_profile(client, "octocat").name, "Mona")
        client.get.assert_called_once_with("users/octocat")

    def test_rejects_invalid_login_without_request(self):
        client = Mock()
        with self.assertRaises(ValueError):
            collect_profile(client, "not/a/login")
        client.get.assert_not_called()

    def test_collect_repositories_filters_forks_and_sorts(self):
        client = Mock()
        client.paginate.return_value = iter([
            {"name": "z", "html_url": "u/z", "stargazers_count": 1, "forks_count": 0, "fork": False, "private": False},
            {"name": "fork", "html_url": "u/f", "stargazers_count": 99, "forks_count": 0, "fork": True, "private": False},
            {"name": "a", "html_url": "u/a", "stargazers_count": 5, "forks_count": 2, "fork": False, "private": False},
            {"name": "private", "private": True},
        ])
        self.assertEqual([r.name for r in collect_repositories(client, "octocat")], ["a", "z"])

    def test_collect_activity_uses_search_totals(self):
        client = Mock()
        client.get.side_effect = [APIResponse({"total_count": n}, 200, {}) for n in (4, 7, 5)]
        activity = collect_activity(client, "octocat")
        self.assertEqual((activity.merged_pull_requests, activity.opened_issues, activity.closed_issues), (4, 7, 5))
        self.assertEqual(client.get.call_count, 3)

    def test_collect_activity_rejects_incomplete_results(self):
        client = Mock()
        client.get.return_value = APIResponse({"total_count": 3, "incomplete_results": True}, 200, {})
        with self.assertRaisesRegex(GitHubAPIError, "incomplete search results"):
            collect_activity(client, "octocat")

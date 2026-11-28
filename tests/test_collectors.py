import unittest
from unittest.mock import Mock

from gh_contribution_insights.client import APIResponse
from gh_contribution_insights.collectors import collect_profile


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

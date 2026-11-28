import json
import unittest
from unittest.mock import patch

from gh_contribution_insights.client import APIResponse, GitHubClient


class FakeResponse:
    status = 200
    headers = {"x-ratelimit-remaining": "42"}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return json.dumps({"login": "octocat"}).encode()


class ClientTests(unittest.TestCase):
    @patch("gh_contribution_insights.client.urlopen", return_value=FakeResponse())
    def test_get_decodes_json_and_sends_headers(self, mocked_open):
        response = GitHubClient(token="secret").get("users/octocat", {"page": 2})

        self.assertEqual(response.data["login"], "octocat")
        self.assertEqual(response.remaining_requests, 42)
        request = mocked_open.call_args.args[0]
        self.assertIn("page=2", request.full_url)
        self.assertEqual(request.get_header("Authorization"), "Bearer secret")

    def test_missing_rate_limit_header_is_none(self):
        response = APIResponse({}, 200, {})
        self.assertIsNone(response.remaining_requests)


if __name__ == "__main__":
    unittest.main()

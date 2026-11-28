import json
from io import BytesIO
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from gh_contribution_insights.client import APIResponse, GitHubAPIError, GitHubClient


class FakeResponse:
    status = 200
    headers = {"X-RateLimit-Remaining": "42"}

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
        self.assertNotIn("Authorization", request.headers)

    def test_missing_rate_limit_header_is_none(self):
        response = APIResponse({}, 200, {})
        self.assertIsNone(response.remaining_requests)

    def test_paginate_stops_at_limit(self):
        client = GitHubClient()
        client.get = unittest.mock.Mock(side_effect=[
            APIResponse(list(range(100)), 200, {}), APIResponse(list(range(100, 200)), 200, {})
        ])
        self.assertEqual(list(client.paginate("items", limit=101)), list(range(101)))
        self.assertEqual(client.get.call_count, 2)
        self.assertEqual(client.get.call_args.args[1], {"per_page": 100, "page": 2})

    @patch("gh_contribution_insights.client.urlopen")
    def test_rate_limit_reports_retry_after(self, mocked_open):
        mocked_open.side_effect = HTTPError(
            "https://api.github.com", 429, "limited", {"Retry-After": "30"}, BytesIO(b"")
        )
        with self.assertRaisesRegex(GitHubAPIError, "Retry after 30 seconds"):
            GitHubClient(token="").get("items")

    @patch("gh_contribution_insights.client.urlopen", side_effect=TimeoutError)
    def test_timeout_is_reported_as_api_error(self, _mocked_open):
        with self.assertRaisesRegex(GitHubAPIError, "timed out"):
            GitHubClient(token="").get("items")

    def test_paginate_rejects_negative_limit(self):
        with self.assertRaises(ValueError):
            list(GitHubClient().paginate("items", limit=-1))


if __name__ == "__main__":
    unittest.main()

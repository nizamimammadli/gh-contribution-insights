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

    def test_paginate_stops_at_limit(self):
        client = GitHubClient()
        client.get = unittest.mock.Mock(side_effect=[
            APIResponse(list(range(100)), 200, {}), APIResponse([100], 200, {})
        ])
        self.assertEqual(list(client.paginate("items", limit=101)), list(range(101)))
        self.assertEqual(client.get.call_count, 2)

    def test_paginate_rejects_negative_limit(self):
        with self.assertRaises(ValueError):
            list(GitHubClient().paginate("items", limit=-1))


if __name__ == "__main__":
    unittest.main()

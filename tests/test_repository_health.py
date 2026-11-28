import io
import json
import unittest
from unittest.mock import Mock, call, patch

from gh_contribution_insights.cli import main
from gh_contribution_insights.client import APIResponse, GitHubAPIError
from gh_contribution_insights.repository_health import build_repository_health


class RepositoryHealthTests(unittest.TestCase):
    def setUp(self):
        self.api = Mock()

    def responses(self, *payloads):
        self.api.get.side_effect = [APIResponse(payload, 200, {}) for payload in payloads]

    def test_bounded_public_snapshot(self):
        self.responses(
            {"private": False, "visibility": "public", "full_name": "o/r", "archived": True},
            [
                {"draft": True, "published_at": "2026-04-01T00:00:00Z"},
                {"draft": False, "prerelease": False, "published_at": "2026-01-01T00:00:00Z"},
                {"draft": False, "prerelease": True, "published_at": "2026-03-01T00:00:00Z"},
            ],
            {"workflow_runs": [
                {"status": "completed", "conclusion": "success", "run_started_at": "2026-01-01T00:00:00Z",
                 "updated_at": "2026-01-01T00:01:00Z"},
                {"status": "completed", "conclusion": "failure", "run_started_at": "2026-01-01T00:00:00Z",
                 "updated_at": "2026-01-01T00:03:00Z"},
                {"status": "queued", "conclusion": None},
                {"status": "completed", "conclusion": "cancelled", "run_started_at": "2026-01-01T00:00:00Z",
                 "updated_at": "2025-12-31T23:59:00Z"},
            ]},
        )
        report = build_repository_health("o/r", client=self.api, limit=4)
        self.assertTrue(report["repository"]["archived"])
        self.assertEqual(report["releases"]["published_in_sample"], 2)
        self.assertEqual(report["releases"]["latest_published_at"], "2026-03-01T00:00:00Z")
        self.assertEqual(report["releases"]["latest_stable_published_at"], "2026-01-01T00:00:00Z")
        self.assertEqual(report["actions"]["conclusions"], {"success": 1, "failure": 1, "cancelled": 1})
        self.assertEqual(report["actions"]["duration_samples"], 2)
        self.assertEqual(report["actions"]["approximate_median_elapsed_seconds"], 120)
        self.assertEqual(self.api.get.call_args_list, [
            call("repos/o/r"), call("repos/o/r/releases", {"per_page": 4}),
            call("repos/o/r/actions/runs", {"per_page": 4}),
        ])

    def test_nonpublic_repository_stops_before_querying_releases_and_actions(self):
        self.responses({"private": False, "visibility": "internal"})
        with self.assertRaisesRegex(GitHubAPIError, "public repository"):
            build_repository_health("o/r", client=self.api)
        self.api.get.assert_called_once_with("repos/o/r")

    def test_empty_repository_does_not_claim_measurements(self):
        self.responses({"private": False, "visibility": "public"}, [], {"workflow_runs": []})
        report = build_repository_health("o/r", client=self.api)
        self.assertIsNone(report["releases"]["latest_published_at"])
        self.assertIsNone(report["actions"]["approximate_median_elapsed_seconds"])

    def test_invalid_arguments_never_request_data(self):
        for repository, limit in [("o/..", 30), ("o/r?x=1", 30), ("o/r", 0), ("o/r", 101)]:
            with self.subTest(repository=repository, limit=limit), self.assertRaises(ValueError):
                build_repository_health(repository, client=self.api, limit=limit)
        self.api.get.assert_not_called()

    @patch("gh_contribution_insights.cli.build_repository_health", return_value={"schema_version": 1})
    def test_repository_cli_defaults_to_json(self, build):
        output = io.StringIO()
        with patch("sys.stdout", output):
            self.assertEqual(main(["o/r", "--repository", "--sample-limit", "4"]), 0)
        self.assertEqual(json.loads(output.getvalue()), {"schema_version": 1})
        build.assert_called_once_with("o/r", limit=4)

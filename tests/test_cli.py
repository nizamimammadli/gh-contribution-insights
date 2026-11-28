import io
import unittest
from unittest.mock import patch

from gh_contribution_insights.cli import main
from gh_contribution_insights.models import Profile, Report


class CLITests(unittest.TestCase):
    @patch("gh_contribution_insights.cli.build_report", return_value=Report(Profile("octocat", None, "u", 0, 0)))
    def test_json_command(self, build):
        output = io.StringIO()
        with patch("sys.stdout", output):
            status = main(["octocat", "--format", "json", "--compact", "--include-forks"])
        self.assertEqual(status, 0)
        self.assertIn('"login":"octocat"', output.getvalue())
        build.assert_called_once_with("octocat", include_forks=True)

    @patch("gh_contribution_insights.cli.build_report", side_effect=ValueError("bad login"))
    def test_errors_return_status_two(self, _build):
        error = io.StringIO()
        with patch("sys.stderr", error):
            self.assertEqual(main(["bad/login"]), 2)
        self.assertIn("bad login", error.getvalue())

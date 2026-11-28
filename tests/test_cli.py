import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from gh_contribution_insights.cli import main
from gh_contribution_insights.models import Profile, Report


class CLITests(unittest.TestCase):
    @patch("gh_contribution_insights.cli.build_report", return_value=Report(Profile("octocat", None, "u", 0, 0)))
    def test_snapshot_records_version_and_settings(self, _build):
        output = io.StringIO()
        with patch("sys.stdout", output):
            self.assertEqual(main(["octocat", "--snapshot", "--include-forks"]), 0)
        value = json.loads(output.getvalue())
        self.assertEqual(value["report_type"], "public-profile")
        self.assertEqual(value["schema_version"], 1)
        self.assertEqual(value["settings"], {"include_forks": True})
        self.assertTrue(value["captured_at"].endswith("+00:00"))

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

    @patch("gh_contribution_insights.cli.build_report", return_value=Report(Profile("octocat", "Móna", "u", 0, 0)))
    def test_html_file_is_utf8_and_existing_file_is_preserved(self, _build):
        with TemporaryDirectory() as directory:
            destination = Path(directory, "report.html")
            args = ["octocat", "--format", "html", "-o", str(destination)]
            self.assertEqual(main(args), 0)
            initial = destination.read_text(encoding="utf-8")
            self.assertIn("Móna", initial)
            with patch("sys.stderr", io.StringIO()):
                self.assertEqual(main(args), 2)
            self.assertEqual(destination.read_text(encoding="utf-8"), initial)

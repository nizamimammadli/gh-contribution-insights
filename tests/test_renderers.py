import json
import unittest

from gh_contribution_insights.models import Profile, Report, RepositorySummary
from gh_contribution_insights.renderers import render_json, render_markdown


class RendererTests(unittest.TestCase):
    def setUp(self):
        self.report = Report(Profile("octocat", "Mona 🐙", "url", 0, 0))

    def test_pretty_json_is_valid_and_unicode_preserving(self):
        value = render_json(self.report)
        self.assertIn("🐙", value)
        self.assertEqual(json.loads(value)["profile"]["login"], "octocat")

    def test_compact_json_has_no_formatting_whitespace(self):
        value = render_json(self.report, pretty=False)
        self.assertNotIn("\n", value)
        self.assertIn('"login":"octocat"', value)

    def test_markdown_renders_and_escapes_repository_table(self):
        report = Report(self.report.profile, (RepositorySummary("a|b", "url", 2, 1, False),))
        value = render_markdown(report)
        self.assertIn("# GitHub contribution report: octocat", value)
        self.assertIn("[a\\|b](url) | 2 | 1", value)

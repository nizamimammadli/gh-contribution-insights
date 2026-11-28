import json
import unittest

from gh_contribution_insights.models import Profile, Report
from gh_contribution_insights.renderers import render_json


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

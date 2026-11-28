import csv
from io import StringIO
import json
import unittest

from gh_contribution_insights.models import Profile, Report, RepositorySummary
from gh_contribution_insights.renderers import render_csv, render_html, render_json, render_markdown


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

    def test_csv_has_stable_columns_and_escapes_formula_like_names(self):
        report = Report(self.report.profile, (RepositorySummary("=example", "https://github.com/a/b", 2, 1, True),))
        rows = list(csv.DictReader(StringIO(render_csv(report))))
        self.assertEqual(rows, [{
            "repository": "'=example", "url": "https://github.com/a/b",
            "stars": "2", "forks": "1", "is_fork": "true",
        }])

    def test_html_escapes_profile_text_and_only_links_to_github(self):
        profile = Profile("mona", "<img>", "https://github.com/mona", 1, 0)
        repo = RepositorySummary("<example>", "https://example.test/repo", 2, 1, False)
        output = render_html(Report(profile, (repo,)))
        self.assertIn('<a href="https://github.com/mona">&lt;img&gt;</a>', output)
        self.assertIn("&lt;example&gt;", output)
        self.assertNotIn("https://example.test/repo", output)
        self.assertIn('<label for="repo-query">Filter repositories by name</label>', output)
        self.assertIn('id="repo-count" role="status"', output)
        self.assertIn('id="repositories"', output)

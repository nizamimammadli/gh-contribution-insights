import unittest

from gh_contribution_insights.models import Profile, Report


class ModelTests(unittest.TestCase):
    def test_profile_from_api_and_report_serialization(self):
        profile = Profile.from_api({
            "login": "octocat", "name": None, "html_url": "https://github.com/octocat",
            "public_repos": 8, "followers": 10,
        })
        value = Report(profile).to_dict()
        self.assertEqual(value["profile"]["login"], "octocat")
        self.assertEqual(value["repositories"], ())


if __name__ == "__main__":
    unittest.main()

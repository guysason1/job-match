import unittest

from job_match.matcher import extract_skills, match, normalize_candidate_skills


class ExtractSkillsTests(unittest.TestCase):
    def test_finds_canonical_and_aliases(self):
        found = extract_skills("We use Python3, Postgres and k8s.")
        self.assertEqual(set(found), {"python", "sql", "kubernetes"})

    def test_javascript_is_not_java(self):
        found = extract_skills("Strong JavaScript skills needed.")
        self.assertIn("javascript", found)
        self.assertNotIn("java", found)

    def test_cpp_literal(self):
        self.assertIn("c++", extract_skills("Modern C++ development"))

    def test_counts_mentions(self):
        self.assertEqual(extract_skills("Python, python, PYTHON")["python"], 3)

    def test_no_skills(self):
        self.assertEqual(extract_skills("Great team, free coffee."), {})


class MatchTests(unittest.TestCase):
    def test_perfect_match_scores_100(self):
        report = match("Python and SQL role", ["Python", "SQL"])
        self.assertEqual(report.score, 100.0)
        self.assertEqual(report.missing, [])

    def test_missing_skills_reported(self):
        report = match("Python, React and Docker", ["Python"])
        self.assertEqual(report.matched, ["python"])
        self.assertEqual(set(report.missing), {"react", "docker"})
        self.assertAlmostEqual(report.score, 100 / 3)

    def test_required_skills_weigh_double(self):
        # Python is required (weight 2), React plain (weight 1):
        # having only Python earns 2/3, not 1/2.
        filler = "Our office is in Tel Aviv near the train station and the team eats lunch together every day. "
        report = match("Required: Python. " + filler + "We also use React daily.", ["Python"])
        self.assertEqual(report.weights["python"], 2.0)
        self.assertAlmostEqual(report.score, 200 / 3)

    def test_candidate_aliases_normalized(self):
        self.assertEqual(normalize_candidate_skills(["Postgres", "JS"]), {"sql", "javascript"})

    def test_empty_job_scores_zero(self):
        report = match("No tech mentioned here.", ["Python"])
        self.assertEqual(report.score, 0.0)

    def test_to_dict_is_json_ready(self):
        data = match("Python role", ["Python"]).to_dict()
        self.assertEqual(data["score"], 100.0)
        self.assertEqual(data["matched"], ["python"])


if __name__ == "__main__":
    unittest.main()

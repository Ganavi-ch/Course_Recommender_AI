import unittest
from unittest.mock import patch

import app


class RecommendFallbackTests(unittest.TestCase):
    def test_invalid_gemini_error_uses_fallback(self):
        profile = {
            "id": "beginner_analyst",
            "name": "Aarav",
            "goal": "Become a junior data analyst.",
            "known_skills": ["spreadsheets"],
        }
        catalogue = [
            {
                "id": "python-basics",
                "title": "Python Foundations",
                "level": "Beginner",
                "duration_weeks": 3,
                "prerequisites": [],
                "skills_taught": ["python", "functions", "variables"],
                "goal_keywords": ["python", "data"],
            },
            {
                "id": "data-literacy",
                "title": "Data Literacy and Spreadsheets",
                "level": "Beginner",
                "duration_weeks": 2,
                "prerequisites": [],
                "skills_taught": ["data literacy", "spreadsheets"],
                "goal_keywords": ["data", "analysis"],
            },
        ]

        with patch("app.gemini_reasons", side_effect=Exception("API key not valid")):
            result = app.recommend(profile, catalogue, use_gemini=True)

        self.assertEqual(result["explanation_source"], "deterministic fallback")
        # The agent returns the focused path to the best goal-matched course,
        # not every eligible item in the catalogue.
        self.assertEqual(len(result["learning_path"]), 1)


if __name__ == "__main__":
    unittest.main()

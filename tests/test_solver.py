"""Tests for the Exam Doubt Solver. Run from the project root:

    python -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from solver import load_knowledge_base, solve  # noqa: E402

CONCEPTS = load_knowledge_base()


class KnowledgeBaseTest(unittest.TestCase):
    def test_at_least_30_concepts(self):
        self.assertGreaterEqual(len(CONCEPTS), 30)

    def test_all_subjects_present(self):
        subjects = {c["subject"] for c in CONCEPTS}
        self.assertTrue({"maths", "physics", "chemistry", "biology"} <= subjects)

    def test_every_concept_is_complete(self):
        required = (
            "short_answer", "steps", "memory_trick",
            "practice_question", "practice_answer", "key_terms",
        )
        for concept in CONCEPTS:
            for field in required:
                self.assertTrue(concept[field], f"{concept['id']} missing {field}")
            self.assertGreaterEqual(len(concept["steps"]), 4, concept["id"])
            self.assertGreaterEqual(len(concept["key_terms"]), 3, concept["id"])


class MatchingTest(unittest.TestCase):
    def test_photosynthesis_returns_all_five_parts(self):
        result = solve("How do plants make food by photosynthesis?", CONCEPTS)
        self.assertTrue(result["matched"])
        self.assertEqual(result["concept_id"], "photosynthesis")
        self.assertTrue(result["short_answer"])
        self.assertGreaterEqual(len(result["steps"]), 4)
        self.assertTrue(result["memory_trick"])
        self.assertTrue(result["practice_question"])
        self.assertTrue(result["practice_answer"])

    def test_maths_doubt_returns_its_steps(self):
        result = solve("How do I solve a quadratic equation?", CONCEPTS)
        self.assertTrue(result["matched"])
        self.assertEqual(result["concept_id"], "quadratic-equations")
        self.assertIn("ax² + bx + c", result["short_answer"])
        self.assertGreaterEqual(len(result["steps"]), 5)

    def test_pythagoras_doubt(self):
        result = solve("Explain the pythagoras theorem for a right triangle", CONCEPTS)
        self.assertTrue(result["matched"])
        self.assertEqual(result["concept_id"], "pythagoras-theorem")

    def test_sky_blue_doubt(self):
        result = solve("why is the sky blue", CONCEPTS)
        self.assertTrue(result["matched"])
        self.assertEqual(result["concept_id"], "why-sky-blue")

    def test_unrelated_doubt_gets_honest_reply(self):
        result = solve(
            "Which celebrity couple got married in the latest gossip news?",
            CONCEPTS,
        )
        self.assertFalse(result["matched"])
        self.assertIn("not covered", result["message"])
        # Closest topics list may be empty or short, but must never
        # present a fabricated answer.
        self.assertNotIn("short_answer", result)

    def test_translations_present_for_matched_concept(self):
        result = solve("What is photosynthesis?", CONCEPTS)
        self.assertTrue(result["matched"])
        self.assertGreaterEqual(len(result["key_terms"]), 3)
        for term in result["key_terms"]:
            self.assertTrue(term["term"])
            self.assertTrue(term["hindi"], term)
            self.assertTrue(term["telugu"], term)
        terms = {t["term"] for t in result["key_terms"]}
        self.assertIn("chlorophyll", terms)

    def test_empty_question(self):
        result = solve("   ", CONCEPTS)
        self.assertFalse(result["matched"])


class ApiTest(unittest.TestCase):
    def test_flask_solve_endpoint(self):
        from app import app

        client = app.test_client()
        resp = client.post("/solve", json={"question": "why is the sky blue"})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["matched"])
        self.assertEqual(data["concept_id"], "why-sky-blue")

        bad = client.post("/solve", json={})
        self.assertEqual(bad.status_code, 400)

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertGreaterEqual(health.get_json()["concepts"], 30)


if __name__ == "__main__":
    unittest.main()

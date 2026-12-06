import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from src.ranker import _activity_days, load_candidates, rank_candidates, score
from src.jd_parser import parse_jd
from validate_submission import validate_submission


class PrismTests(unittest.TestCase):
    def test_jd_parser_extracts_skills_location_and_experience(self):
        parsed = parse_jd("Senior AI Engineer, 5-9 years, Python, embeddings, Pune")
        self.assertIn("python", parsed["must_have_skills"])
        self.assertIn("embeddings", parsed["must_have_skills"])
        self.assertIn("pune", parsed["preferred_locations"])
        self.assertEqual(parsed["experience_range"], (5, 9))

    def test_activity_recency_uses_current_date_not_a_stale_constant(self):
        self.assertEqual(_activity_days("2026-01-01", date(2026, 1, 31)), 30)

    def test_loader_rejects_malformed_and_empty_datasets(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "candidates.jsonl"
            source.write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "empty"):
                load_candidates(str(source))
            source.write_text("{bad json}\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "line 1"):
                load_candidates(str(source))

    def test_ranker_writes_a_valid_ordered_submission_from_demo_data(self):
        sample_path = Path(__file__).parents[1] / "data" / "demo_candidates.jsonl"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "submission.csv"
            rows = rank_candidates(str(sample_path), str(output), top_n=3)
            self.assertEqual(len(rows), 3)
            self.assertEqual(validate_submission(str(output)), [])

    def test_ranker_rejects_non_positive_limits(self):
        with self.assertRaisesRegex(ValueError, "positive"):
            rank_candidates("data/demo_candidates.jsonl", "unused.csv", top_n=0)

    def test_validator_rejects_empty_and_duplicate_submissions(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "submission.csv"
            output.write_text("candidate_id,rank,score,reasoning\n", encoding="utf-8")
            self.assertTrue(any("no candidate rows" in error for error in validate_submission(str(output))))
            with output.open("w", newline="", encoding="utf-8") as target:
                writer = csv.DictWriter(target, fieldnames=["candidate_id", "rank", "score", "reasoning"])
                writer.writeheader()
                writer.writerow({"candidate_id": "CAND_0000001", "rank": 1, "score": "0.9", "reasoning": "first"})
                writer.writerow({"candidate_id": "CAND_0000001", "rank": 2, "score": "0.8", "reasoning": "duplicate"})
            self.assertTrue(any("duplicate" in error for error in validate_submission(str(output))))

    def test_demo_candidates_are_synthetic_and_valid_jsonl(self):
        sample_path = Path(__file__).parents[1] / "data" / "demo_candidates.jsonl"
        candidates = load_candidates(str(sample_path))
        self.assertEqual(len(candidates), 3)
        self.assertTrue(all(candidate["candidate_id"].startswith("CAND_") for candidate in candidates))


if __name__ == "__main__":
    unittest.main()

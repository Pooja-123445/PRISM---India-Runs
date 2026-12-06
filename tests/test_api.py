import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from api import RankRequest, app, get_candidate, rank


class PrismApiTests(unittest.TestCase):
    def test_http_health_rank_and_input_validation(self):
        client = TestClient(app)
        self.assertEqual(client.get("/health").json(), {"status": "ok"})
        response = client.post(
            "/rank",
            json={"top_n": 2, "jd_text": "Python embeddings, Pune"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["returned"], 2)
        self.assertEqual(client.post("/rank", json={"top_n": 0}).status_code, 422)

    def test_rank_endpoint_uses_demo_data_and_limits_results(self):
        response = rank(RankRequest(top_n=2, jd_text="Python embeddings, Pune"))
        self.assertEqual(response["total_candidates_scored"], 3)
        self.assertEqual(response["returned"], 2)
        self.assertIn("must_have_skills", response["jd_analysis"])

    def test_rank_request_rejects_out_of_range_limits(self):
        with self.assertRaises(ValidationError):
            RankRequest(top_n=0)
        with self.assertRaises(ValidationError):
            RankRequest(top_n=1001)

    def test_candidate_lookup_returns_synthetic_profile(self):
        response = get_candidate("CAND_0000001")
        self.assertEqual(response["candidate_id"], "CAND_0000001")
        self.assertIn("prism_score", response)


if __name__ == "__main__":
    unittest.main()

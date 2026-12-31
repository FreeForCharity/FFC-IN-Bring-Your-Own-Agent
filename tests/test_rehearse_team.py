import unittest
from tools.rehearse_team import rehearse


class TeamRehearsalTests(unittest.TestCase):
    def test_independent_cli_workers_and_guardrails(self):
        result = rehearse()
        self.assertEqual(result["mode"], "synthetic-no-live-models-or-github")
        self.assertEqual(result["scenario_count"], 12)
        self.assertTrue(result["passed"], result["scenarios"])
        self.assertTrue(result["scenarios"]["both_discover_same_first"])
        self.assertTrue(result["scenarios"]["only_first_claim_wins"])
        self.assertTrue(result["scenarios"]["second_claim_verified_separately"])
        self.assertTrue(result["scenarios"]["shared_login_serializes"])


if __name__ == "__main__":
    unittest.main()

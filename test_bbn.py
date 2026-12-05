import unittest

from bbn import DietBayesianNetwork


class BayesianNetworkTests(unittest.TestCase):
    def setUp(self):
        self.network = DietBayesianNetwork()

    def test_posterior_distributions_sum_to_one(self):
        result = self.network.infer({
            "goal": "muscle_gain", "activity": "moderate", "health_focus": "none"
        })
        for distribution in result["posterior"].values():
            self.assertAlmostEqual(sum(distribution.values()), 1.0, places=3)

    def test_muscle_gain_increases_high_protein_belief(self):
        muscle = self.network.infer({
            "goal": "muscle_gain", "activity": "moderate", "health_focus": "none"
        })
        maintain = self.network.infer({
            "goal": "maintain_energy", "activity": "moderate", "health_focus": "none"
        })
        self.assertGreater(muscle["posterior"]["protein_need"]["high"], maintain["posterior"]["protein_need"]["high"])

    def test_heart_health_goal_updates_lower_sodium_belief(self):
        result = self.network.infer({
            "goal": "heart_health", "activity": "light", "health_focus": "none"
        })
        self.assertGreaterEqual(result["posterior"]["sodium_style"]["lower"], .75)

    def test_invalid_evidence_is_rejected(self):
        with self.assertRaises(ValueError):
            self.network.infer({"goal": "unknown", "activity": "moderate", "health_focus": "none"})


if __name__ == "__main__":
    unittest.main()

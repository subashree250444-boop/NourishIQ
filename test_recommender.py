import unittest

from recommender import recommend


PROFILE = {
    "age": 22, "height_cm": 165, "weight_kg": 60, "sex": "female",
    "activity": "moderate", "goal": "weight_balance", "diet": "vegetarian",
    "health_focus": "none", "servings": 2, "allergies": ["peanuts"],
}


class RecommenderTests(unittest.TestCase):
    def test_returns_four_meal_categories(self):
        result = recommend(PROFILE)
        self.assertEqual([meal["category"] for meal in result["meals"]], ["breakfast", "lunch", "dinner", "snack"])
        self.assertEqual(result["meals"][0]["servings"], 2)

    def test_diet_and_allergen_filters_are_applied(self):
        result = recommend(PROFILE)
        for meal in result["meals"]:
            self.assertIn("vegetarian", meal["diets"])
            self.assertNotIn("peanuts", meal["allergens"])


if __name__ == "__main__":
    unittest.main()

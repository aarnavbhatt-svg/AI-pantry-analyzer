import unittest
from unittest.mock import patch

from api.index import calculate_nutrition, ingredient_grams, parse_ingredient


def profile(name='Test food'):
    return {
        'fdc_id': 123,
        'description': name,
        'nutrients': {
            'calories': 200, 'protein': 10, 'carbs': 30,
            'fat': 5, 'fiber': 4, 'sodium': 100,
        },
    }


class NutritionTests(unittest.TestCase):
    def test_weight_is_exact_and_volume_is_estimated(self):
        self.assertEqual(ingredient_grams(parse_ingredient('100 g oats')), (100, False))
        grams, estimated = ingredient_grams(parse_ingredient('1 cup oat milk'))
        self.assertAlmostEqual(grams, 241.31976, places=3)
        self.assertTrue(estimated)
        self.assertEqual(ingredient_grams(parse_ingredient('1 cup mixed greens')), (None, True))

    def test_calculates_per_serving_and_daily_totals(self):
        recipes = [
            {'meal': 'Breakfast', 'ingredients': ['100 g oats']},
            {'meal': 'Lunch', 'ingredients': ['100 g chickpeas']},
            {'meal': 'Dinner', 'ingredients': ['100 g rice']},
        ]
        with patch('api.index.lookup_usda_food', side_effect=lambda name: profile(name)):
            result = calculate_nutrition(recipes, 2)
        self.assertEqual(result['status'], 'verified')
        self.assertEqual(result['coverage_percent'], 100)
        self.assertEqual(result['meals']['Breakfast']['per_serving']['calories']['value'], 100)
        self.assertEqual(result['daily']['calories']['value'], 300)
        self.assertEqual(result['daily']['protein']['value'], 15)
        self.assertFalse(result['daily']['protein']['estimated'])

    def test_unmatched_ingredient_marks_totals_as_estimates(self):
        recipes = [
            {'meal': 'Breakfast', 'ingredients': ['100 g oats', 'spice blend to taste']},
            {'meal': 'Lunch', 'ingredients': ['100 g chickpeas']},
            {'meal': 'Dinner', 'ingredients': ['100 g rice']},
        ]
        with patch('api.index.lookup_usda_food', side_effect=lambda name: profile(name)):
            result = calculate_nutrition(recipes, 1)
        self.assertEqual(result['status'], 'estimated')
        self.assertEqual(result['coverage_percent'], 75)
        self.assertIn('spice blend to taste', result['unmatched_ingredients'])
        self.assertTrue(result['daily']['calories']['estimated'])

    def test_no_database_matches_shows_unavailable(self):
        recipes = [
            {'meal': 'Breakfast', 'ingredients': ['1 mystery item']},
            {'meal': 'Lunch', 'ingredients': ['1 unknown item']},
            {'meal': 'Dinner', 'ingredients': ['1 imaginary item']},
        ]
        with patch('api.index.lookup_usda_food', return_value=None):
            result = calculate_nutrition(recipes, 1)
        self.assertEqual(result['status'], 'unavailable')
        self.assertIsNone(result['daily']['calories']['value'])


if __name__ == '__main__':
    unittest.main()

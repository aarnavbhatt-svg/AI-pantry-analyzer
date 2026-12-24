import unittest
from unittest.mock import patch

from api.index import calculate_nutrition, ingredient_grams, parse_ingredient, search_usda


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
        grams, estimated = ingredient_grams(parse_ingredient('1 cup spinach'))
        self.assertEqual(grams, 30)
        self.assertTrue(estimated)
        self.assertEqual(ingredient_grams(parse_ingredient('1 cup mixed greens')), (None, True))

    def test_reference_portions_and_states(self):
        for line, grams in [('1½ cups cooked rice', 237), ('1 cup dry rice', 185),
                            ('2 tbsp peanut butter', 32), ('½ cup cooked garbanzo beans', 82),
                            ('2 large eggs', 100), ('2 tsp extra virgin olive oil', 9),
                            ('1 garlic clove', 3), ('1 oz spinach', 28.3495),
                            ('1 cup chopped tomatoes', 180), ('1/2 kg quinoa', 500),
                            ('1 cup (45 g) spinach', 45), ('.5 cup spinach', 15),
                            ('1-1/2 cups spinach', 45)]:
            with self.subTest(line=line):
                parsed = parse_ingredient(line, nutrition=True)
                self.assertAlmostEqual(ingredient_grams(parsed)[0], grams, places=3)

    def test_household_measures_do_not_depend_on_search(self):
        ingredients = [
            '2 eggs', '1 cup spinach', '1 tbsp olive oil', '1 cup rolled oats',
            '1 banana', '1 tbsp peanut butter', '1 cup cooked rice', '1 cup cooked chickpeas',
            '1 cup chopped tomatoes', '2 tbsp lemon juice', '1 tsp salt', '1 tbsp chopped parsley',
            '100 g chicken breast', '1 cup cooked quinoa', '1 tsp paprika', '1 cup chopped broccoli',
            '1 tsp black pepper', '1 cup chopped onion',
        ]
        recipes = [{'meal': name, 'ingredients': ingredients[i:i + 6]}
                   for i, name in zip((0, 6, 12), ('Breakfast', 'Lunch', 'Dinner'))]
        with patch('api.index.search_usda') as search:
            result = calculate_nutrition(recipes, 2)
        search.assert_not_called()
        self.assertEqual(result['included_count'], 18)
        self.assertEqual(result['issues'], [])
        self.assertTrue(result['daily']['calories']['estimated'])

    def test_reference_totals_and_changes(self):
        recipes = [{'meal': 'Lunch', 'ingredients': ['100 g cooked rice']},
                   {'meal': 'Dinner', 'ingredients': ['2 eggs']}]
        result = calculate_nutrition(recipes, 2)
        self.assertEqual(result['daily']['calories']['value'], 136.5)
        self.assertEqual(result['meals']['Dinner']['per_serving']['calories']['value'], 71.5)
        self.assertEqual(calculate_nutrition(recipes, 1)['daily']['calories']['value'], 273)
        recipes[0]['ingredients'] = ['100 g dry rice']
        self.assertEqual(calculate_nutrition(recipes, 2)['daily']['calories']['value'], 254)

    def test_counts_lines_and_distinguishes_failure_reasons(self):
        recipes = [{'meal': 'Lunch', 'ingredients': ['100 g spinach', 'salt to taste', '1 package rice']},
                   {'meal': 'Dinner', 'ingredients': ['100 g spinach', '20 g mystery']}]
        with patch('api.index.search_usda', return_value=None):
            result = calculate_nutrition(recipes, 1)
        self.assertEqual(result['coverage_percent'], 40)
        self.assertEqual(result['matched_count'], 4)
        self.assertEqual(result['daily']['calories']['value'], 46)
        self.assertTrue(result['daily']['calories']['partial'])
        self.assertEqual([i['reasons'] for i in result['issues']],
                         [['missing_quantity'], ['unknown_measure'], ['no_match']])

    def test_missing_nutrients_are_never_zero(self):
        with patch('api.index.lookup_usda_food', return_value={'nutrients': {'fat': 0}}):
            result = calculate_nutrition([{'meal': 'Lunch', 'ingredients': ['100 g food']}], 1)
        for summary in [result['daily'], result['meals']['Lunch']['per_serving']]:
            self.assertIsNone(summary['protein']['value'])
            self.assertEqual(summary['fat']['value'], 0)
        self.assertTrue(result['partial'])

    def test_search_skips_misleading_first_hit_and_wrong_unit(self):
        search_usda.cache_clear()
        self.addCleanup(search_usda.cache_clear)
        food = {'fdcId': 1, 'dataType': 'Foundation', 'description': 'Pear candy',
                'foodNutrients': [{'nutrientId': 1008, 'unitName': 'KJ', 'value': 999},
                                  {'nutrientId': 1003, 'unitName': 'G', 'value': 1}]}
        with patch('api.index.httpx.post') as post:
            post.return_value.json.return_value = {'foods': [food, dict(food, fdcId=2, description='Pears, raw')]}
            self.assertEqual(search_usda('pear')['fdc_id'], 2)
            self.assertEqual(search_usda('pear')['nutrients'], {'protein': 1})
            self.assertIsNone(search_usda('peanut'))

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

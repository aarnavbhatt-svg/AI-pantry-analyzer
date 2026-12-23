import unittest

from api.index import ingredient_is_used, parse_ingredient, smart_shopping_list


def prefs(pantry, diet='Meat Eater', excluded=None):
    return {
        'ingredients': pantry,
        'diet_type': diet,
        'excluded_ingredients': excluded or [],
    }


def recipes(*ingredient_lists):
    return [{'ingredients': ingredients} for ingredients in ingredient_lists]


class IngredientParsingTests(unittest.TestCase):
    def test_unicode_and_mixed_fractions(self):
        half = parse_ingredient('½ cup rice')
        mixed = parse_ingredient('1 1/2 cups rice')
        self.assertEqual(half['name'], 'rice')
        self.assertAlmostEqual(half['base_amount'], 118.294, places=2)
        self.assertAlmostEqual(mixed['base_amount'], 354.882, places=2)

    def test_quantified_pantry_still_matches_recipe_ingredient(self):
        self.assertTrue(ingredient_is_used('2 cups chickpeas', '1 cup cooked chickpeas, drained'))


class SmartShoppingListTests(unittest.TestCase):
    def test_water_is_always_assumed_available(self):
        shopping, alternatives, checks = smart_shopping_list(
            recipes(['2 cups water']), prefs([])
        )
        self.assertEqual((shopping, alternatives, checks), ([], [], []))

    def test_duplicates_are_combined_and_pantry_quantity_is_subtracted(self):
        plan = recipes(
            ['1 tbsp olive oil'],
            ['2 tsp olive oil'],
            ['1 tbsp olive oil'],
        )
        shopping, alternatives, checks = smart_shopping_list(plan, prefs(['1 tbsp olive oil']))
        self.assertEqual(shopping, ['5 tsp olive oil'])
        self.assertEqual(alternatives, [])
        self.assertEqual(checks, [])

    def test_unknown_pantry_quantity_becomes_a_check_not_a_purchase(self):
        plan = recipes(['1 cup rice'], ['1/2 cup rice'], ['1 cup rice'])
        shopping, alternatives, checks = smart_shopping_list(plan, prefs(['rice']))
        self.assertEqual(shopping, [])
        self.assertEqual(alternatives, [])
        self.assertEqual(len(checks), 1)
        self.assertIn('2.5 cups rice', checks[0].lower())

    def test_pantry_alternative_is_offered_before_purchase(self):
        plan = recipes(['2 tbsp butter'])
        shopping, alternatives, checks = smart_shopping_list(plan, prefs(['olive oil']))
        self.assertEqual(shopping, [])
        self.assertEqual(checks, [])
        self.assertEqual(alternatives, [{
            'needed': '2 tbsp butter',
            'use_instead': 'Olive oil',
        }])

    def test_incompatible_alternative_is_not_offered(self):
        plan = recipes(['2 tbsp olive oil'])
        shopping, alternatives, _checks = smart_shopping_list(
            plan, prefs(['butter'], diet='Vegan')
        )
        self.assertEqual(shopping, ['2 tbsp olive oil'])
        self.assertEqual(alternatives, [])

    def test_unquantified_missing_ingredient_is_listed_without_false_precision(self):
        plan = recipes(['Salt to taste'])
        shopping, alternatives, checks = smart_shopping_list(plan, prefs([]))
        self.assertEqual(shopping, ['Amount as needed salt'])
        self.assertEqual(alternatives, [])
        self.assertEqual(checks, [])

    def test_one_ingredient_with_mixed_measures_is_one_list_item(self):
        plan = recipes(['1 cup spinach'], ['100 g spinach'])
        shopping, _alternatives, _checks = smart_shopping_list(plan, prefs([]))
        self.assertEqual(len(shopping), 1)
        self.assertIn('spinach', shopping[0].lower())
        self.assertIn('+', shopping[0])


if __name__ == '__main__':
    unittest.main()

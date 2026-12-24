import unittest
import httpx
from api import index as backend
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
    def test_render_tuna_salmon_couscous_day(self):
        # Original a59e407 response counted 3/7, 4/8 and 0/9.
        recipes = [
            dict(meal='Breakfast', ingredients=[
                '75 g pasta (dry)',
                '55 g canned tuna, drained',
                '5 ml oil (vegetable oil)',
                '3 g garlic, minced',
                '5 ml soy sauce',
                'Pinch of pepper',
                'Pinch of salt']),
            dict(meal='Lunch', ingredients=[
                '80 g rice (dry)',
                '150 ml water',
                '70 g salmon fillet, cut into bite‑size pieces',
                '5 ml oil (vegetable oil)',
                '5 ml soy sauce',
                '3 g garlic, minced',
                'Pinch of pepper',
                'Pinch of salt']),
            dict(meal='Dinner', ingredients=[
                '60 g couscous (dry)',
                '80 ml hot water',
                '120 g canned mixed beans, drained',
                '30 g corn kernels, canned, drained',
                '5 ml oil (vegetable oil)',
                '5 ml vinegar (white or apple cider)',
                'Pinch of paprika',
                'Pinch of pepper',
                'Pinch of salt']),
        ]
        # FNDDS 2707351 includes liquid. Never treat it as drained solids.
        search_usda.cache_clear()
        self.addCleanup(search_usda.cache_clear)
        candidate = dict(fdcId=2707351, description=backend.USDA['2707351']['description'],
                         dataType='Survey (FNDDS)', foodNutrients=[
                             dict(nutrientId=1008, unitName='KCAL', value=backend.USDA['2707351']['nutrients']['calories'])])
        with patch('api.index.usda_request', return_value={'foods': [candidate]}) as request:
            result = calculate_nutrition(recipes, 1)
        request.assert_called_once_with('search', query='canned drained mixed bean')
        self.assertEqual([m['included_count'] for m in result['meals'].values()], [5, 6, 5])
        self.assertEqual((result['included_count'], result['total_count'], result['coverage_percent']),
                         (16, 24, 67))
        self.assertEqual(result['matched_count'], 23)
        self.assertEqual({k: v['value'] for k, v in result['daily'].items()},
                         dict(calories=1151.9, protein=49.8, carbs=173.3, fat=26.6, fiber=7.3, sodium=838.0))
        self.assertTrue(all(v['partial'] for v in result['daily'].values()))
        for issue in result['issues']:
            expected = 'missing_quantity' if issue['ingredient'].startswith('Pinch') else 'no_match'
            self.assertEqual(issue['reasons'], [expected])

    def test_usda_food_identity_and_portions(self):
        score = backend.usda_match_score
        self.assertGreater(score('vegetable oil', 'Vegetable oil, NFS'), 0)
        self.assertGreater(score('canned tuna', 'Fish, tuna, canned'), 0)
        self.assertGreater(score('dry couscous', 'Couscous, dry'), score('dry couscous', 'Couscous, cooked'))
        for name, desc in [('canned tuna', 'Fish, tuna, light, canned in oil, drained solids'),
                           ('salmon', 'Vegetarian fillets'), ('salmon', 'Fish, salmon, smoked'),
                           ('vegetable oil', 'Vegetable oil, palm kernel'),
                           ('canned drained corn', 'Corn, canned, creamed')]:
            self.assertEqual(score(name, desc), 0)
        for line, fdc in [('60 g couscous (dry)', 169699), ('60 g cooked couscous', 169700),
                          ('55 g canned tuna in oil, drained', 173708), ('55 g canned tuna, drained', 2706311),
                          ('70 g salmon fillet, cut into bite-size pieces', 175167),
                          ('30 g corn kernels, canned, drained', 169214), ('5 ml oil (vegetable oil)', 2710180)]:
            self.assertEqual(backend.FOODS[parse_ingredient(line, nutrition=True)['name']], fdc)
        self.assertEqual(ingredient_grams(parse_ingredient('80 ml hot water', nutrition=True))[0], 80)
        self.assertEqual(ingredient_grams(parse_ingredient('1 tbsp vegetable oil', nutrition=True))[0], 14)
        backend.usda_portions.cache_clear()
        self.addCleanup(backend.usda_portions.cache_clear)
        with patch('api.index.usda_request', return_value={'foodPortions': [
                dict(portionDescription='1 tablespoon', gramWeight=14, modifier='21000'),
                dict(portionDescription='Quantity not specified', gramWeight=14)]}):
            self.assertEqual(backend.usda_portions(2710180), [('tablespoon', 1, 14)])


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

    def test_reference_day(self):
        recipes = [{'meal': 'Breakfast', 'ingredients': ['2 eggs', '1 cup spinach', '1 tsp avocado oil', '1 clove of garlic', '1 tsp taco seasoning']},
           {'meal': 'Lunch', 'ingredients': ['1 cup cooked rice', '1 can kidney beans, drained', '6 green olives', '1 tbsp red wine vinegar', '1 tbsp olive oil, divided']},
           {'meal': 'Dinner', 'ingredients': ['100 g chicken breast', '1 cup canned black beans', '2 tbsp sliced black olives', '1 tbsp balsamic vinegar', '2 garlic cloves, minced', 'seasoning to taste']}]
        with patch('api.index.httpx.post') as post:
            result = calculate_nutrition(recipes, 2)
            single = calculate_nutrition(recipes, 1)
        post.assert_not_called()
        self.assertEqual([s['fdc_id'] for s in result['sources']],
                         [171287, 168462, 173573, 169230, 172243, 168878, 174285, 169096,
                          172240, 171413, 171077, 175188, 169094, 172241, 169230])
        self.assertEqual((result['included_count'], result['total_count'], result['coverage_percent']),
                         (15, 16, 94))
        # SR Legacy food_nutrient.csv, amounts scaled by portion grams and divided by two.
        self.assertEqual({k: v['value'] for k, v in result['daily'].items()},
                         dict(calories=632.6, protein=38.5, carbs=76.1, fat=19.3, fiber=16.9, sodium=1167.9))
        self.assertTrue(all(v['partial'] for v in result['daily'].values()))
        self.assertEqual(result['issues'][0]['missing'], ['fiber'])
        self.assertEqual(result['issues'][1]['reasons'], ['missing_quantity', 'no_match'])
        for key, field in result['daily'].items():
            self.assertAlmostEqual(single['daily'][key]['value'], 2 * field['value'], delta=.16)
            self.assertAlmostEqual(sum(m['per_serving'][key]['value'] for m in result['meals'].values()),
                                   field['value'], delta=.2)

    def test_quantity_and_can_state(self):
        for line, grams in [('2 large garlic cloves', 6), ('1 can kidney beans, drained', 266),
                            ('1 cup canned garbanzo beans, drained and rinsed', 152),
                            ('1 (15 oz) can pinto beans', 425.2425),
                            ('1 (15 oz) can pinto beans, drained', None)]:
            self.assertEqual(ingredient_grams(parse_ingredient(line, nutrition=True))[0], grams)
        result = calculate_nutrition([dict(meal='Dinner', ingredients=[
            '1/0 tsp salt', '-1 tbsp olive oil', '0 g spinach', 'garlic', '1 tbsp oil'])], 1)
        self.assertEqual([i['reasons'] for i in result['issues']],
                         [['invalid_quantity']] * 3 + [['missing_quantity'], ['no_match']])
        self.assertIsNone(result['daily']['calories']['value'])

    @patch.dict('os.environ', USDA_API_KEY=' sentinel ')
    def test_provider_errors_and_safe_logs(self):
        search_usda.cache_clear()
        req = httpx.Request('POST', 'https://example.org')
        with patch('api.index.httpx.post') as post, self.assertLogs(backend.app.logger, 'INFO') as logs:
            for response, reason in [(httpx.ReadTimeout('sentinel'), 'timeout'),
                                     (httpx.Response(429, request=req), 'rate_limit'),
                                     (httpx.Response(403, request=req), 'key_rejected'),
                                     (httpx.Response(200, json={'foods': []}, request=req), 'no_match')]:
                post.side_effect = [response]
                result = calculate_nutrition([dict(meal='Lunch', ingredients=['1 cup pear'])], 1)
                self.assertEqual(result['issues'][0]['reasons'], [reason])
                self.assertEqual(post.call_args.kwargs['headers']['X-Api-Key'], 'sentinel')
                self.assertNotIn('params', post.call_args.kwargs)
        self.assertNotIn('sentinel', str(logs.output))
        self.assertIn('status=429', str(logs.output))
        search_usda.cache_clear()
        with patch.dict('os.environ', USDA_API_KEY='DEMO_KEY'), patch('api.index.httpx.post') as post:
            self.assertEqual(backend.lookup_usda_food('pear')['error'], 'key_missing')
            post.assert_not_called()

    @patch.dict('os.environ', USDA_API_KEY='test')
    def test_remote_portions_and_detail_timeout(self):
        backend.usda_portions.cache_clear()
        self.addCleanup(backend.usda_portions.cache_clear)
        req = httpx.Request('GET', 'https://example.org')
        data = dict(fdcId=169230, foodPortions=[
            dict(amount=1, gramWeight=3, modifier='clove', measureUnit={'name': 'undetermined'})])
        recipes = [dict(meal='Dinner', ingredients=['2 cloves garlic', '100 g garlic'])]
        with patch.dict(backend.FOODS, clear=True), patch('api.index.search_usda', return_value={
                **backend.USDA['169230'], 'fdc_id': 169230, 'portions': []}) as search, patch('api.index.httpx.get') as get:
            search.return_value.pop('portions')
            get.side_effect = [httpx.ReadTimeout('timeout'), httpx.Response(200, json=data, request=req)]
            result = calculate_nutrition(recipes, 1)
            self.assertEqual(result['included_count'], 1)
            self.assertEqual(result['issues'][0]['reasons'], ['timeout'])
            result = calculate_nutrition(recipes, 1)
            self.assertEqual(result['included_count'], 2)
            self.assertEqual(result['daily']['calories']['value'], round(149 * 1.06, 1))

    @patch.dict('os.environ', USDA_API_KEY='test')
    def test_search_skips_misleading_first_hit_and_wrong_unit(self):
        search_usda.cache_clear()
        self.addCleanup(search_usda.cache_clear)
        food = {'fdcId': 1, 'dataType': 'Foundation', 'description': 'Pear candy',
                'foodNutrients': [{'nutrientId': 1008, 'unitName': 'KJ', 'value': 999},
                                  {'nutrientId': 1003, 'unitName': 'G', 'value': 1}]}
        with patch('api.index.httpx.post') as post:
            post.return_value.status_code = 200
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

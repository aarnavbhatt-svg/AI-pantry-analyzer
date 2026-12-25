import copy
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from groq import RateLimitError

from api.index import PlanValidationError, app, recent_meals, time_minutes, unavailable_nutrition, validate_plan


def preferences(**changes):
    prefs = {
        'persona': 'Dormant/Sedentary',
        'diet_type': 'Vegan',
        'cuisine': 'Mediterranean',
        'effort': 'Low (under 15 mins/no-cook)',
        'equipment': 'Full kitchen',
        'spending': 'Budget-friendly',
        'servings': 1,
        'ingredients': ['oats', 'chickpeas', 'rice'],
        'excluded_ingredients': [],
        'use_first': ['oats'],
    }
    prefs.update(changes)
    return prefs


def valid_plan():
    return {
        'recipes': [
            {
                'meal': 'Breakfast', 'title': 'Oat bowl',
                'prep_time': '5 min', 'cook_time': '5 min',
                'ingredients': ['1 cup oats', '1 cup oat milk', '1 tbsp peanut butter'],
                'steps': ['Combine the oats and oat milk.', 'Top with peanut butter.'],
            },
            {
                'meal': 'Lunch', 'title': 'Chickpea salad',
                'prep_time': '10 min', 'cook_time': '0 min',
                'ingredients': ['1 cup chickpeas', '2 cups greens', '1 tbsp olive oil'],
                'steps': ['Combine all ingredients and serve.'],
            },
            {
                'meal': 'Dinner', 'title': 'Quick rice bowl',
                'prep_time': '5 min', 'cook_time': '10 min',
                'ingredients': ['1 cup rice', '1 cup black beans', '2 tbsp vegan cheese'],
                'steps': ['Warm the rice and beans in a pot.', 'Top with vegan cheese.'],
            },
        ],
        'macros': {'protein': '65g', 'carbs': '190g', 'fats': '48g'},
        'shopping_list': ['greens', 'black beans', 'oat milk'],
        'ingredient_analysis': [],
    }


class ConstraintValidationTests(unittest.TestCase):
    def assert_code(self, code, plan, prefs=None):
        with self.assertRaises(PlanValidationError) as caught:
            validate_plan(plan, prefs or preferences())
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def test_valid_plan_gets_checked_metadata(self):
        result = validate_plan(valid_plan(), preferences())
        self.assertEqual(result['validation']['status'], 'requirements_checked')
        self.assertEqual(result['validation']['time_limit_minutes'], 15)

    def test_vegan_dairy_is_rejected(self):
        plan = valid_plan()
        plan['recipes'][0]['ingredients'].append('1/2 cup cow milk')
        error = self.assert_code('diet_restriction', plan)
        self.assertIn('Breakfast', error.failed_meals)

    def test_labelled_vegan_substitutes_are_allowed(self):
        plan = valid_plan()
        plan['recipes'][0]['ingredients'] += ['1 tbsp almond butter', '2 tbsp coconut cream']
        validate_plan(plan, preferences())

    def test_vegetarian_meat_stock_is_rejected(self):
        plan = valid_plan()
        plan['recipes'][2]['ingredients'].append('1 cup chicken stock')
        self.assert_code('diet_restriction', plan, preferences(diet_type='Vegetarian'))

    def test_total_prep_and_cook_time_is_enforced(self):
        plan = valid_plan()
        plan['recipes'][1]['prep_time'] = '8 min'
        plan['recipes'][1]['cook_time'] = '10 min'
        self.assert_code('time_limit', plan)

    def test_time_ranges_use_the_upper_bound(self):
        self.assertEqual(time_minutes('10-15 minutes', 'time'), 15)
        self.assertEqual(time_minutes('1 hour 15 minutes', 'time'), 75)

    def test_microwave_only_rejects_stovetop_steps(self):
        plan = valid_plan()
        plan['recipes'][2]['steps'] = ['Saute the rice and beans in a skillet.']
        self.assert_code(
            'equipment_restriction', plan,
            preferences(equipment='Microwave only'),
        )

    def test_no_cook_rejects_heating_steps(self):
        plan = valid_plan()
        plan['recipes'][0]['steps'] = ['Microwave the oats for two minutes.']
        self.assert_code('equipment_restriction', plan, preferences(equipment='No-cook'))

    def test_no_cook_allows_pre_cooked_ingredients(self):
        plan = valid_plan()
        plan['recipes'][2]['steps'] = ['Combine the pre-cooked rice with the beans and serve.']
        validate_plan(plan, preferences(equipment='No-cook'))

    def test_specialty_appliances_are_not_assumed(self):
        plan = valid_plan()
        plan['recipes'][0]['steps'] = ['Blend the oats and oat milk until smooth.']
        self.assert_code('equipment_restriction', plan)

    def test_each_meal_must_use_the_typed_pantry(self):
        plan = valid_plan()
        plan['recipes'][1]['ingredients'] = ['2 cups lettuce', '1 tomato']
        plan['recipes'][1]['steps'] = ['Combine the lettuce and tomato.']
        self.assert_code('pantry_not_used', plan)

    def test_every_use_first_item_must_be_used(self):
        self.assert_code(
            'priority_ingredient_missing', valid_plan(),
            preferences(use_first=['oats', 'lentils'], ingredients=['oats', 'chickpeas', 'rice', 'lentils']),
        )

    def test_excluded_ingredient_in_steps_is_rejected(self):
        plan = valid_plan()
        plan['recipes'][1]['steps'].append('Finish with cilantro.')
        self.assert_code(
            'excluded_ingredient', plan,
            preferences(excluded_ingredients=['cilantro']),
        )

    def test_recent_basic_dish_is_rejected_even_when_renamed(self):
        self.assert_code(
            'recipe_repetition', valid_plan(),
            preferences(_recent_meals=[
                {'meal': 'Breakfast', 'title': 'Easy berry oat bowl', 'ingredients': ['oats']},
            ]),
        )

    def test_different_recent_meals_are_allowed(self):
        validate_plan(valid_plan(), preferences(_recent_meals=[
            {'meal': 'Breakfast', 'title': 'Savory tofu scramble', 'ingredients': ['tofu']},
        ]))

    def test_recent_meal_input_is_bounded_and_normalized(self):
        result = recent_meals(json.dumps([
            {'meal': 'Dinner', 'title': '  Lentil soup  ', 'ingredients': ['1 cup lentils']},
        ]))
        self.assertEqual(result[0]['title'], 'Lentil soup')


class FakeCompletions:
    def __init__(self, plans):
        self.plans = iter(plans)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(copy.deepcopy(kwargs))
        plan = next(self.plans)
        if isinstance(plan, Exception):
            raise plan
        content = json.dumps(plan)
        choice = SimpleNamespace(
            finish_reason='stop',
            message=SimpleNamespace(content=content),
        )
        return SimpleNamespace(choices=[choice])


class RegenerationTests(unittest.TestCase):
    def post_plan(self, equipment, results):
        completions = FakeCompletions(results)
        form = preferences(equipment=equipment, ingredients='oats, chickpeas, rice',
                           use_first='oats', excluded_ingredients='')
        with patch('api.index.client') as client:
            client.chat.completions = completions
            response = app.test_client().post('/api/pantry', data=form)
        return response, completions.calls

    def test_first_request_guides_each_setup_and_stops_on_429(self):
        for setup, method in [('Full kitchen', 'fork'), ('Microwave only', 'microwave-safe'),
                              ('Stovetop only', 'pots'), ('No-cook', 'ready-to-eat')]:
            with self.subTest(setup=setup):
                error = RateLimitError('private provider detail', response=httpx.Response(
                    429, request=httpx.Request('POST', 'https://example.test')), body=None)
                response, calls = self.post_plan(setup, [error])
                self.assertEqual(response.status_code, 429)
                self.assertEqual(response.headers['Retry-After'], '60')
                self.assertEqual(len(calls), 1)
                messages = calls[0]['messages']
                self.assertIn('Never blend', messages[0]['content'])
                rules = json.loads(messages[1]['content'])['hard_requirements']
                self.assertEqual(rules['allowed_equipment'], setup)
                self.assertIn(method, rules['equipment_methods'])

    def test_dinner_equipment_repair_stops_on_provider_limit(self):
        rejected = valid_plan()
        rejected['recipes'][2]['steps'] = ['Bake the rice in the oven.']
        error = RateLimitError('private provider detail', response=httpx.Response(
            429, request=httpx.Request('POST', 'https://example.test'),
            headers={'Retry-After': '37'}), body={'error': {'code': 'json_validate_failed'}})
        response, calls = self.post_plan('Stovetop only', [rejected, error])
        self.assertEqual(len(calls), 2)
        repair = calls[1]['messages'][-1]['content']
        self.assertIn('Dinner', repair)
        self.assertIn('Stovetop only', repair)
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers['Retry-After'], '37')
        self.assertEqual(response.json['code'], 'provider_rate_limited')
        self.assertIn('try again in 37 seconds', response.json['error'])
        self.assertNotIn('private provider detail', response.json['error'])

    def test_endpoint_regenerates_only_failed_meal(self):
        rejected = valid_plan()
        rejected['recipes'][0]['ingredients'].append('1 cup cow milk')
        completions = FakeCompletions([rejected, valid_plan()])
        fake_client = SimpleNamespace(
            chat=SimpleNamespace(completions=completions),
        )
        form = {
            'persona': 'Dormant/Sedentary', 'diet_type': 'Vegan',
            'cuisine': 'Mediterranean', 'effort': 'Low (under 15 mins/no-cook)',
            'equipment': 'Full kitchen', 'spending': 'Budget-friendly',
            'servings': '1', 'ingredients': 'oats, chickpeas, rice',
            'use_first': 'oats', 'excluded_ingredients': '',
        }
        with patch('api.index.client', fake_client), patch('api.index.calculate_nutrition', return_value=unavailable_nutrition()):
            response = app.test_client().post('/api/pantry', data=form)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(completions.calls), 2)
        repair = completions.calls[1]['messages'][-1]['content']
        self.assertIn('Breakfast', repair)
        self.assertIn('Replace only these failing meals', repair)


if __name__ == '__main__':
    unittest.main()

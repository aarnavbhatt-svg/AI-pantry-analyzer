import copy
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from groq import RateLimitError

from api.index import app


def nutrition_result():
    units = {'calories': 'kcal', 'protein': 'g', 'carbs': 'g', 'fat': 'g', 'fiber': 'g', 'sodium': 'mg'}
    values = {'calories': 1800, 'protein': 58, 'carbs': 195, 'fat': 38, 'fiber': 25, 'sodium': 1400}
    return {
        'source': 'USDA FoodData Central', 'source_url': 'https://fdc.nal.usda.gov/',
        'status': 'estimated', 'coverage_percent': 90,
        'daily': {key: {'value': value, 'unit': units[key], 'estimated': True} for key, value in values.items()},
        'meals': {}, 'unmatched_ingredients': [], 'note': 'Estimated portions.',
    }


def preferences():
    return {
        'persona': 'Dormant/Sedentary', 'diet_type': 'Vegan',
        'cuisine': 'Mediterranean', 'effort': 'Low (under 15 mins/no-cook)',
        'equipment': 'Full kitchen', 'spending': 'Budget-friendly',
        'servings': 1, 'ingredients': ['oats', 'chickpeas', 'rice'],
        'excluded_ingredients': [], 'use_first': ['oats'],
    }


def current_plan():
    return {
        'recipes': [
            {'meal': 'Breakfast', 'title': 'Oat bowl', 'prep_time': '5 min', 'cook_time': '5 min',
             'ingredients': ['1 cup oats', '1 cup oat milk'], 'steps': ['Combine and warm in a pot.']},
            {'meal': 'Lunch', 'title': 'Chickpea salad', 'prep_time': '10 min', 'cook_time': '0 min',
             'ingredients': ['1 cup chickpeas', '2 cups greens'], 'steps': ['Combine and serve.']},
            {'meal': 'Dinner', 'title': 'Rice bowl', 'prep_time': '5 min', 'cook_time': '10 min',
             'ingredients': ['1 cup rice', '1 cup black beans'], 'steps': ['Warm in a pot and serve.']},
        ],
        'macros': {'protein': '60g', 'carbs': '180g', 'fats': '40g'},
        'ingredient_analysis': [],
    }


def replacement(title='Apple cinnamon oats'):
    return {
        'recipe': {
            'meal': 'Breakfast', 'title': title, 'prep_time': '5 min', 'cook_time': '5 min',
            'ingredients': ['1 cup oats', '1 apple', '1 cup oat milk'],
            'steps': ['Combine the oats, apple, and oat milk in a pot and warm.'],
        },
        'macros': {'protein': '58g', 'carbs': '195g', 'fats': '38g'},
        'ingredient_analysis': [],
    }


class FakeCompletions:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(copy.deepcopy(kwargs))
        choice = SimpleNamespace(
            finish_reason='stop',
            message=SimpleNamespace(content=json.dumps(next(self.responses))),
        )
        return SimpleNamespace(choices=[choice])


class MealSwapTests(unittest.TestCase):
    def test_swap_stops_on_provider_rate_limit(self):
        payload = {'meal': 'Breakfast', 'reason': 'Too complicated',
                   'plan': current_plan(), 'preferences': preferences()}
        with patch('api.index.client') as client:
            create = client.chat.completions.create
            create.side_effect = RateLimitError('limited', response=httpx.Response(
                429, request=httpx.Request('POST', 'https://example.test')), body=None)
            response = app.test_client().post('/api/swap-meal', json=payload)
        create.assert_called_once()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json['code'], 'provider_rate_limited')

    def test_swap_uses_actual_portions_and_current_servings(self):
        plan = current_plan()
        for recipe, ingredient in zip(plan['recipes'], ['100 g oats', '100 g cooked chickpeas', '100 g cooked rice']):
            recipe['ingredients'] = [ingredient]
        new = replacement()
        new['recipe']['ingredients'] = ['50 g rolled oats', '100 g apple']
        fake = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions([new])))
        payload = {'meal': 'Breakfast', 'reason': 'Too complicated', 'plan': plan,
                   'preferences': dict(preferences(), servings=2)}
        with patch('api.index.client', fake):
            response = app.test_client().post('/api/swap-meal', json=payload)
        self.assertEqual(response.status_code, 200)
        nutrition = response.get_json()['nutrition']
        self.assertEqual(nutrition['meals']['Lunch']['per_serving']['calories']['value'], 82)
        self.assertEqual(nutrition['daily']['calories']['value'], round((379 / 2 + 52 + 164 + 130) / 2, 1))

    def test_only_target_meal_changes_and_totals_refresh(self):
        before = current_plan()
        completions = FakeCompletions([replacement()])
        fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
        payload = {
            'meal': 'Breakfast', 'reason': 'Unfamiliar ingredients',
            'details': 'Use common fruit', 'cuisine': '',
            'preferences': preferences(), 'plan': before,
        }
        with patch('api.index.client', fake_client), patch('api.index.calculate_nutrition', return_value=nutrition_result()):
            response = app.test_client().post('/api/swap-meal', json=payload)
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result['recipes'][0]['title'], 'Apple cinnamon oats')
        self.assertEqual(result['recipes'][1], before['recipes'][1])
        self.assertEqual(result['recipes'][2], before['recipes'][2])
        self.assertEqual(result['macros']['carbs'], '≈195g')
        self.assertTrue(any('apple' in item.lower() for item in result['shopping_list']))

    def test_invalid_first_replacement_is_regenerated(self):
        invalid = replacement('Cheesy oats')
        invalid['recipe']['ingredients'].append('1 cup cow milk')
        completions = FakeCompletions([invalid, replacement()])
        fake_client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
        payload = {
            'meal': 'Breakfast', 'reason': 'Too complicated', 'details': '',
            'cuisine': '', 'preferences': preferences(), 'plan': current_plan(),
        }
        with patch('api.index.client', fake_client), patch('api.index.calculate_nutrition', return_value=nutrition_result()):
            response = app.test_client().post('/api/swap-meal', json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(completions.calls), 2)


if __name__ == '__main__':
    unittest.main()

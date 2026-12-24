"""Rebuild with python -m api.extract_usda <SR ZIP> <survey ZIP> from
https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip
https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2024-10-31.zip
"""
import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

from api.foods import FOODS, SURVEY_FOODS

NUTRIENTS = {'1008': 'calories', '1003': 'protein', '1005': 'carbs',
             '1004': 'fat', '1079': 'fiber', '1093': 'sodium'}


def rows(archive, table):
    path, = (p for p in archive.namelist() if p.endswith('/' + table + '.csv'))
    with archive.open(path) as data:
        yield from csv.DictReader(io.TextIOWrapper(data, encoding='latin1'))


def extract(archive, survey=False):
    survey_ids = set(SURVEY_FOODS.values())
    ids = survey_ids if survey else set(FOODS.values()) - survey_ids
    foods = {int(row['fdc_id']): dict(description=row['description'], nutrients={}, portions=[])
             for row in rows(archive, 'food') if int(row['fdc_id']) in ids}
    assert ids == foods.keys()
    # This survey release labels nutrients by legacy nutrient number.
    keys = ({r['nutrient_nbr']: NUTRIENTS[r['id']] for r in rows(archive, 'nutrient')
             if r['id'] in NUTRIENTS} if survey else NUTRIENTS)
    for row in rows(archive, 'food_nutrient'):
        food = foods.get(int(row['fdc_id']))
        key = keys.get(row['nutrient_id'])
        if food and key and row['amount']:
            food['nutrients'][key] = float(row['amount'])
    for row in rows(archive, 'food_portion'):
        food = foods.get(int(row['fdc_id']))
        if food and survey:
            # FNDDS stores the count and measure together, and a numeric modifier.
            match = re.fullmatch(r'([0-9.]+) (cup|tablespoon|teaspoon|standard can)', row['portion_description'])
            if match and float(row['gram_weight']) > 0:
                food['portions'].append([match[2], float(match[1]), float(row['gram_weight'])])
        elif food and row['amount'] and float(row['amount']) > 0:
            food['portions'].append([row['modifier'], float(row['amount']), float(row['gram_weight'])])
    assert all(food["nutrients"] for food in foods.values())
    return foods


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as source:
        records = extract(source)
    with zipfile.ZipFile(sys.argv[2]) as source:
        records.update(extract(source, survey=True))
    Path(__file__).with_name('usda.json').write_text(json.dumps(records, sort_keys=True, indent=2) + '\n')

"""Rebuild with python -m api.extract_usda <downloaded ZIP> from
https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_sr_legacy_food_csv_2018-04.zip
"""
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

from api.foods import FOODS

NUTRIENTS = {'1008': 'calories', '1003': 'protein', '1005': 'carbs',
             '1004': 'fat', '1079': 'fiber', '1093': 'sodium'}


def rows(archive, table):
    with archive.open(f'FoodData_Central_sr_legacy_food_csv_2018-04/{table}.csv') as data:
        yield from csv.DictReader(io.TextIOWrapper(data, encoding='latin1'))


def extract(archive):
    ids = set(FOODS.values())
    foods = {int(row['fdc_id']): dict(description=row['description'], nutrients={}, portions=[])
             for row in rows(archive, 'food') if int(row['fdc_id']) in ids}
    assert ids == foods.keys()
    for row in rows(archive, 'food_nutrient'):
        food = foods.get(int(row['fdc_id']))
        key = NUTRIENTS.get(row['nutrient_id'])
        if food and key and row['amount']:
            food['nutrients'][key] = float(row['amount'])
    for row in rows(archive, 'food_portion'):
        food = foods.get(int(row['fdc_id']))
        if food and row['amount'] and float(row['amount']) > 0:
            food['portions'].append([row['modifier'], float(row['amount']), float(row['gram_weight'])])
    return foods


if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as source:
        records = extract(source)
    Path(__file__).with_name('usda.json').write_text(json.dumps(records, sort_keys=True, indent=2) + '\n')

# Alpaka project status

**Last reported Render deployment** — [`ea318fa`](https://github.com/aarnavbhatt-svg/AI-pantry-analyzer/commit/ea318fa) on `main`. Local HEAD and the GitHub push are confirmed. Production behavior for this revision still needs verification.

**Release goal** — Validate the web planner on [Render](https://ai-pantry-analyzer.onrender.com/) before preparing an iOS TestFlight build.

## Architecture and key files

- **Web** — `templates/index.html` contains the planner, pantry inputs, preferences, recipe history, shopping list, meal swaps and nutrition display.
- **Backend** — Render runs Flask with `gunicorn api.index:app`. In `api/index.py`, `POST /api/pantry` generates plans through Groq and `POST /api/swap-meal` replaces one meal. The server validates recipe constraints and calculates shopping needs and nutrition.
- **Nutrition** — `api/foods.py` maps normalized ingredients to USDA FoodData Central IDs. `api/usda.json` contains verified SR Legacy and FNDDS records built by `api/extract_usda.py`. The backend searches USDA for additional foods and requests portion weights when needed. It scales known nutrients by grams, sums them and divides by servings.
- **Accounts** — `api/static/auth.js` handles Supabase authentication and saved plans. `supabase/migrations/` defines profiles, plans and account deletion.
- **iOS** — `mobile/scripts/build-web.mjs` packages the shared interface for Capacitor. The app uses Render for meal requests. See `mobile/README.md` and `mobile/ios/`.

## Local generation fix (not deployed)

Dinner failed equipment validation, triggering a repair request. Groq rate-limited that request and the backend returned a generic 503. Initial requests and repairs now include setup-specific methods. Validation remains intact. Plans and swaps stop immediately on upstream 429 and return retry guidance using Groq’s delay in seconds or a 60-second fallback.

All 48 tests passed locally on Python 3.10.11, including mocked first requests for all four setups, dinner rejection followed by 429, and swap throttling. Next, after an authorized release, check first-pass equipment compliance and retry messages on Render.

## Confirmed fixes and tests

At `ea318fa`, **45 Python tests passed** locally, covering recipe constraints, shopping lists, meal swaps and nutrition. The preceding Render build logged HTTP 200 for the configured USDA credential check and food searches. Matching still rejected valid results.

Revision `ea318fa` removes preparation wording from searches, preserves dry, cooked and drained states, recognizes generic USDA descriptions and reads survey portion weights. It distinguishes missing quantities from unsuccessful matches. Unknown nutrient values stay unknown and incomplete totals are labeled partial.

The same 24 ingredient lines produced these results in the regression test, with the remote search response controlled for reproducibility.

| Meal | Previous | Updated |
| --- | ---: | ---: |
| Breakfast | 3/7 | 5/7 |
| Lunch | 4/8 | 6/8 |
| Dinner | 0/9 | 5/9 |
| **Day** | **7/24 (29%)** | **16/24 (67%)** |

## Open issues and next steps

1. Confirm Render shows `ea318fa` as **Live**. Check logs for `credential_check` and `status=200`. Generate a fresh plan and inspect **Nutrition & notes → Review USDA matches**. Saved plans may retain older totals.
2. Use `test_render_tuna_salmon_couscous_day` in `tests/test_nutrition.py` for the exact baseline. Of 23 identified foods, seven pinches lack measurable quantities. The remaining line is 120 g drained mixed beans. The generic canned blend includes liquid. Require measured spices and a verified drained blend or individual bean weights before counting them.
3. Test a meal swap and a serving change on Render. Check per-person totals, partial warnings and shopping quantities. Record any failures with the exact ingredient lines and reason codes.
4. Preserve the unfinished, uncommitted pantry edits in `templates/index.html`. Keep them separate from release builds. Before TestFlight, confirm the Apple Developer team and bundle ID, then run `npm run preflight` from `mobile/`.

## Run tests

From the repository root with Python 3.11, create the environment once and run the suite.

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
```

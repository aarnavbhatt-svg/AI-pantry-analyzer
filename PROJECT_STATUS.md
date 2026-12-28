# Alpaka project status

**Last reported Render deployment** — [`ea318fa`](https://github.com/aarnavbhatt-svg/AI-pantry-analyzer/commit/ea318fa) on `main`. The redesign follows `cbf1756` on main. No deployment requested. Production revision and behavior still need verification.

**Release goal** — Validate the web planner on [Render](https://ai-pantry-analyzer.onrender.com/) before preparing an iOS TestFlight build.

## Portfolio demo polish (pending deployment)

- Added inline username checks, neutral signup guidance and direct guest access to an illustrative plan. Pantry suggestions follow diet and exclusions. Rate limits show retry guidance and incomplete nutrition totals carry partial labels. Updated the tracked mobile web bundle with v1 pantry storage. Unfinished v2 edits remain separate.
- JavaScript syntax and diff checks passed. Mock Chrome walkthrough at 390 and 1280 px covered signup, sign-in controls, demo, recipe details, onboarding, vegan exclusions, plan and swap 429s, and partial nutrition.
- After approval, verify on Render with a fresh signup and confirmation link if delivered, an existing Google account and OAuth return, and one live meal plan. Custom SMTP is still pending. No Supabase settings changed.

## Architecture and key files

- **Web** — `templates/index.html` contains the planner, pantry inputs, preferences, recipe history, shopping list, meal swaps and nutrition display.
- **Backend** — Render runs Flask with `gunicorn api.index:app`. In `api/index.py`, `POST /api/pantry` generates plans through Groq and `POST /api/swap-meal` replaces one meal. The server validates recipe constraints and calculates shopping needs and nutrition.
- **Nutrition** — `api/foods.py` maps normalized ingredients to USDA FoodData Central IDs. `api/usda.json` contains verified SR Legacy and FNDDS records built by `api/extract_usda.py`. The backend searches USDA for additional foods and requests portion weights when needed. It scales known nutrients by grams, sums them and divides by servings.
- **Accounts** — `api/static/auth.js` handles Supabase authentication and saved plans. `supabase/migrations/` defines profiles, plans and account deletion.
- **iOS** — `mobile/scripts/build-web.mjs` packages the shared interface for Capacitor. The app uses Render for meal requests. See `mobile/README.md` and `mobile/ios/`.

## Alpaka frontend redesign

The web UI and tracked Capacitor web bundle include the redesign using existing v1 pantry storage. Unfinished v2 inventory and sync edits remain local only. Clean Flask route and asset checks passed. Offline Chrome smoke passed on the rebuilt bundle for onboarding, ingredient persistence, example recipes, shopping, nutrition, saved, profile and help. Next, verify live services and native iOS separately before release.

Final polish — Aligned onboarding, account dialogs, navigation, loading feedback, small-screen spacing and reduced motion. Canceling saved-plan edits now preserves the pantry. Added direct return paths from Welcome, example plans and recipe details. Local Chrome walkthrough passed at 320, 390, 768 and 1280 px with mock authentication, generation and swaps. Checked 844×390 landscape, keyboard navigation, legal content, and a temporary Capacitor web build in Chrome. Next, verify live providers, Safari and native iOS camera, keyboard, safe areas and printing.

Privacy policy, Terms of use and Support now share the curved sage header, logo and responsive layout. Added section links, numbered fixes and a Support link in the app footer. Flask checks confirmed original article text, titles, dates and link destinations. Chrome at 390 and 1280 px passed navigation and overflow checks. Temporary Capacitor build preserved the hosted links. Next, verify them on iOS after an authorized release. No support request was sent.

Swap Meal and How Alpaka Works now share the sage header and logo. Swap shows the selected recipe, keeps the existing inputs and preserves them on errors. Help includes a three-step guide and expandable answers. Local Chrome at 390 and 1280 px passed help navigation, cancel/Escape, mocked 429 and manual retry, unchanged other meals, refreshed shopping and nutrition, and demo restrictions. Temporary Capacitor packaging passed. Next, verify live swaps and native keyboard layout on iOS.

Shopping List and Nutrition share the curved sage header and logo with tab-specific titles. Added checklist progress, pantry notes, daily totals with coverage, per-meal nutrient rows and restyled USDA match details. Local Chrome checks at 390 and 1280 px passed with example and mock plans, including empty lists, saved checkmarks, mock clipboard success/fallback, partial and unavailable data, and match review. Temporary Capacitor packaging passed. Next, verify native clipboard, printing and live USDA results. No backend changes.

Saved and Profile now share the curved sage header and Alpaka logo. Saved cards show all three meals, servings, cuisine and diet. Profile groups account controls, editable preferences and help. Chrome at 390 and 1280 px passed the local walkthrough of empty and populated Saved, guest save/reload/open/remove, shopping checkmarks, preference edits, welcome/help navigation and simulated account access/sign-out. Temporary Capacitor packaging passed. Next, verify live Supabase sync and native iOS layout.

Meals now shares Home’s curved sage header. Added an example shortcut, illustrated breakfast/lunch/dinner cards, available per-serving calories with partial labels, and focused recipe details with ingredients, numbered steps and back navigation. Chrome at 390 and 1280 px passed the local walkthrough with mocked 429, generation, swap, partial nutrition, saved shopping checks and simulated print expansion/restoration. Temporary Capacitor packaging passed. Next, check native rendering, system printing and live provider data.

Home and pantry now reuse the sage contour header and Alpaka logo. Updated photo picker and preview, manual entry, quick adds, priority and removal rows, preferences and plan actions. Chrome at 390 and 1280 px passed the focused local flow including reload, photo preview/removal, preference edits, example, mocked 429 and generation, recipe details, swap and saved shopping checks. Temporary Capacitor build retained camera and library controls. Next, verify native capture and live generation on a configured device.

Sign-in and registration now share the full-screen sage welcome artwork, logo, underlined fields and bottom mode links. Existing Supabase calls are unchanged. Chrome checks at 390 and 1280 px covered the unconfigured state and mocked registration, username availability, email confirmation, sign-in error and success, reset request, Google handoff, password visibility and returning to setup. Temporary Capacitor web packaging passed. Next, verify real Supabase authentication and iOS keyboard behavior on a configured device.

Redesigned welcome, sign-in and registration, six-step preferences and review, Home with pantry input and photo preview, Meals with expandable recipes and swaps, shopping, USDA estimates and match review, Saved, Profile and help. Shared web assets are copied by the Capacitor build. Welcome now uses the supplied alpaca logo, sage contours and a curved ivory panel. The app header uses the same mark. No dish photos are assumed. The local-only v2 pantry draft preserves inventory IDs, expiry and priority on reload.

First-time guests and signed-in users now enter six-step onboarding with illustrated choices. Completed preferences still skip setup. Replay via Profile → Welcome & setup or /#welcome. Verified in Chrome at 390 and 1280 px, including guest entry, Back/Next, persistence, replay and a simulated sign-in event. Temporary Capacitor web build passed. Next, verify on-device logo rendering and real sign-in.

Earlier demo checks covered Chrome at 390 and 1280 px, inspected screenshots and checked overflow. Exercised guest and account entry, keyboard focus, setup navigation, preference and pantry reload, photo selection/removal, example and mocked generation, 429 recovery, recipe expansion, partial nutrition, swap, shopping checks and reopening saved plans. Capacitor web build passed in a temporary copy. No live Groq, Supabase, USDA or native iOS verification. Next, test configured sign-in and live planning separately, then check safe areas and camera on iOS before release.

## Generation fix (pushed as `cbf1756`)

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

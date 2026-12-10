# NutriCraft account setup

The application supports guest use without configuration. To enable email/password accounts, Google sign-in, usernames, password recovery, and cloud-saved plans, connect a Supabase project.

## 1. Create the database objects

Create a Supabase project, open its SQL Editor, and run:

`supabase/migrations/20261210000000_auth_and_plans.sql`

This creates `profiles` and `plans`, enables Row Level Security, installs per-user policies, and creates the new-user profile trigger.

## 2. Configure URLs and email authentication

In Supabase Authentication URL Configuration:

- Set the Site URL to `https://ai-pantry-analyzer.onrender.com`
- Add `https://ai-pantry-analyzer.onrender.com/**` to Redirect URLs
- Add the local development URL when testing locally

Email/password authentication is enabled by default on hosted Supabase projects. Keep email confirmation enabled for production. Configure a production SMTP provider before relying on password recovery at scale.

## 3. Enable Google

Create a Web OAuth client in Google Auth Platform. Add the production site as an authorized JavaScript origin and copy the Supabase callback URL shown on the Supabase Google provider page into Google's authorized redirect URIs.

Add the Google Client ID and Client Secret in Supabase Authentication > Providers > Google. The Google secret belongs in Supabase, never in this repository or the browser.

Use these public pages for the OAuth consent screen:

- Privacy policy: `https://ai-pantry-analyzer.onrender.com/privacy`
- Terms: `https://ai-pantry-analyzer.onrender.com/terms`

## 4. Configure Render

Add these environment variables to the Render web service:

- `SUPABASE_URL`: Project URL from Supabase Project Settings > API
- `SUPABASE_ANON_KEY`: Publishable/anon key from the same page
- `PANTRY_RATE_LIMIT` (optional): Flask-Limiter rule for meal generation, default `20 per hour`
- `RATELIMIT_STORAGE_URI` (optional): use a shared Redis URL when running more than one Render instance; a single instance defaults to in-memory limits

The anon key is intentionally delivered to the browser. Security comes from the Row Level Security policies in the migration. Never use or expose the `service_role` key.

Redeploy the latest commit after saving the environment variables.

## 5. Verify

1. Create an account with email, password, and username.
2. Confirm the email and sign in.
3. Save a plan and verify it appears after signing in on another browser.
4. Sign out and verify guest plans are separate.
5. Test Google sign-in and password recovery.
6. In Supabase, confirm one user cannot read or modify another user's rows.


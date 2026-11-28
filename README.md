# Class connections

React Native Web + TypeScript + Vite frontend for the existing Supabase membership database. All UI changes are on `frontend`. This targets the browser; it is not an Expo/iOS/Android build. No custom application server is needed: Supabase supplies managed Auth and PostgreSQL functions.

## Run

Use Node 24+ and run `npm ci`. Copy `.env.example` to `.env.local`, fill in the two **public** Supabase settings, then `npm run dev`. Without these settings, the app shows clearly marked sample classes and disables sign-in. Existing ingestion `.env` values are not automatically exposed or copied. `npm run build` produces `dist/`; `npm run lint` checks the source.

## Database and sign-in setup (required before live use)

1. Review and run `supabase/migrations/001_directory.sql` in Supabase SQL Editor, in staging first. It targets the schema found in `ingestion:core/db.py`: singular table names, numeric member/course/section IDs, and string semester IDs. No remote migration was run by this task. Back up and compare actual types, grants, policies, exposed views, and existing RPCs first. Existing views/functions can otherwise bypass this directory's protection; audit and revoke old broad contact access.
2. This migration revokes direct browser access to the five source tables and enables RLS. **It also prevents the existing ingestion pipeline's ordinary authenticated user from accessing them.** Move ingestion to a trusted server-only Supabase service-role/secret key (with ingestion authentication disabled), or add a tightly scoped trusted ingestion role. Never give those credentials to this frontend. Test ingestion after applying the migration.
3. Create a Google OAuth **Web application** client. In Google configure authorized JavaScript origins for your local/production site and the authorized redirect URI shown in Supabase (normally `https://PROJECT.supabase.co/auth/v1/callback`). Enable Google in Supabase Authentication → Providers and put the Google client ID and **client secret there only**. Configure the consent screen and test users if still in testing.
4. Set Supabase Auth Site URL to your production origin and add exact local/production callback origins to Redirect URLs, including `http://localhost:5173`. The browser uses PKCE and redirects to the origin. Google verifies the account; Supabase issues the session. See [Supabase Google setup](https://supabase.com/docs/guides/auth/social-sign-in/auth-google).
5. Browser variables: `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` (legacy `VITE_SUPABASE_ANON_KEY` also supported). These are public build-time values. **Never use a service-role key, Google client secret, database password, or ingestion login in a `VITE_` variable.** Changing values requires rebuilding.
6. Members sign in, open **My privacy**, then **Identify my membership**. A database function matches the verified Auth email to exactly one member. Duplicate or different emails require administrator review. After verifying ownership, an admin can insert `(user_id, member_id)` in `directory_private.accounts`; do not give members direct write access. Membership recognition is separate from Google authentication.

Class search accepts course, term, section and type, never names. Opening a section fetches its contacts only after membership is linked. Opt-out updates only the caller's mapping and removes their entire contact record from future section responses; ingestion cannot overwrite it. Existing browser copies cannot be recalled. As requested, unclaimed members are visible by default to verified members; obtain membership consent before launch. For opt-in instead, require an account row with `visible = true` in `directory_members`.

Removing name search does not prevent scraping. The database denies direct contact-table queries, but a linked member can still enumerate sections and save returned contacts. Strong rate limits/abuse controls would require a gateway/Edge Function or other trusted service, not frontend JavaScript.

## Free hosting recommendation

Use **Cloudflare Pages** with a Git integration, production branch `frontend`, build `npm run build`, output directory `dist`, Node 24, and the two public environment variables above. No Functions are required. The free plan currently includes 500 builds/month and 20,000 files per site ([official limits](https://developers.cloudflare.com/pages/platform/limits/)). Configure the final HTTPS domain in Supabase and Google. No deployment or account creation has been performed.

## Recognizing visitors without a login

- A random UUID stored in `localStorage` is a reasonable, disclosed browser identifier for convenience, but clearing storage/private browsing resets it; it does not identify a person or prove enrollment.
- Supabase anonymous Auth provides a managed anonymous user ID and can later link an identity, but still does not prove membership. It uses Supabase's backend, not a custom server. Keep anonymous users excluded from contact access.
- Avoid device fingerprinting: it is probabilistic, invasive, and cannot reliably enforce one-person-one-review. A browser cannot reliably supply a permanent device ID.
- Google + verified membership email is the implemented option. A Supabase email magic link could cover members without Google accounts without a custom server.

## Verification before launch

Use two member accounts and one unlinked Google account. Confirm unlinked/anonymous users cannot retrieve contacts or call visibility updates, direct REST queries to member/enrollment fail, one member cannot modify another's visibility, opted-out members disappear from every section, sign-out clears visible contacts, duplicate-email claiming fails, and imports preserve opt-outs. Audit pre-existing grants/views/functions. The SQL is a migration proposal until applied and tested against your actual Supabase project.

For a reproducible local SQL test, create an empty disposable PostgreSQL database and run `psql -v ON_ERROR_STOP=1 -d YOUR_TEST_DATABASE -f tests/directory.sql`. It creates mock Supabase roles/Auth and ingestion tables, then applies the real migration and exercises role permissions. Never run this fixture against production. Live Google OAuth still requires your project/client configuration and a real browser sign-in.

## Class feedback prototype (separate commit)

Apply optional `supabase/migrations/002_class_feedback.sql` after the directory migration. Open a class section to find its feedback panel. Reviews belong to the course offering (`course_id`, including semester), shared across its sections. Linked members can read reviews. Writing requires an enrollment in that offering and a semester `end_date` earlier than the database's current date. This establishes recorded enrollment, **not proof of completion**. Retain historical enrollment/course/semester rows in ingestion. Missing historical data prevents reviews until an administrator corrects it.

A member can save/update one 1–5 rating plus 20–2000 characters per offering and delete their own review. Database functions enforce ownership, eligibility, validation, and uniqueness regardless of browser manipulation. Authors' IDs, emails, and names are excluded from the read API. Admins can identify authors. Directory opt-out hides contact details, not voluntarily published review text; users can delete reviews separately. Reviews are visible only to linked members.

This is feasible without a custom backend because Supabase hosts the authorization and persistence. Before wider rollout add moderation/reporting, retention rules, and abuse limits. The prototype publishes immediately and has no moderation queue. No fingerprinting is implemented. Avoid free-text identifying details; automatic redaction is not provided. Run `tests/feedback.sql` against the same disposable database after `tests/directory.sql` to test the second migration.

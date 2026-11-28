# Class connections

React + Bootstrap + TypeScript + Vite website. The web screens use semantic HTML and Bootstrap components; React Native Web remains available for existing components. Search courses, sections and labs without signing in, and view first/last names, email and phone. The UI has no member-name search; public Supabase queries can search individual visible members directly. There is no visitor identifier, fingerprint, anonymous account or tracking code. Supabase stores a normal auth session only when someone signs in.

## Run

Use Node 24.3+ (or 26+), `npm ci`, copy `.env.example` to `.env.local`, and set `SUPABASE_ENDPOINT` plus `SUPABASE_PUBLIC_KEY`. Run `npm run dev`. Without configuration, sample classes appear. `npm run build` exports `dist/`; `npm run lint` checks source.

## Database scripts

The previous integration migrations have been replaced with modified versions of your two SQL scripts. Run in this order as the Supabase database owner:

1. `supabase/01_schema.sql`: creates missing tables/indexes, preserves existing tables and rows, and adds `member.directory_visible` if absent. Renames legacy `semesters` only when `semester` is absent. Unlike the original script, it never drops tables. If the previous directory proposal was installed, existing visibility settings are copied once when the new column is added.
2. `supabase/02_permissions.sql`: reconciles grants/RLS and defines the directory functions used by the app. Everyone can read the five tables; `member` returns only visible records. Google-authenticated users can update their own visibility via the function. Direct writes to the source tables are not granted to browser users.

Both scripts are transactional and rerunnable. Correct existing policies are retained. Conflicting old policies and grants are removed so an old unrestricted write policy cannot bypass the new permissions. This intentionally changes existing permissions when they differ, rather than skipping an incorrectly configured policy just because its name exists. Existing tables must have the columns/types from your supplied schema; these scripts do not guess destructive conversions or merge conflicting legacy tables. Duplicate semester year/season pairs or incompatible schemas cause a rollback, preserving data.

The old private account records, if present, are left intact, but there is no membership-claim step. A verified Google email automatically identifies the matching member for opt-out. A mismatch needs a membership email correction by an administrator; Google sign-in cannot prove ownership of a different email. Opted-out members can still read their own privacy setting through `directory_profile`. Public member queries and section lists both hide opted-out rows. Previously copied data cannot be recalled.

The original supplied permissions allowed every signed-in user to edit/delete every source table. This version grants the requested visibility operation instead. Ingestion must use a server-only Supabase service-role/secret key with password-user authentication disabled, or a separately administered ingestion role. Ordinary authenticated ingestion users will not have source-table write access. Source imports should omit `directory_visible` when updating existing members so opt-outs persist.

## Google and keys

Enable Google under Supabase Authentication → Providers. Create a Google OAuth Web client and put its client ID/secret **in Supabase**, not the website. Add the callback URL shown by Supabase to Google (usually `https://PROJECT.supabase.co/auth/v1/callback`), and configure your local/production site origins. Set Supabase Site URL and exact Redirect URLs, including `http://localhost:5173` for local development. See [official Google setup](https://supabase.com/docs/guides/auth/social-sign-in/auth-google).

Vite explicitly exposes only `SUPABASE_ENDPOINT` and `SUPABASE_PUBLIC_KEY` from the Supabase environment variables. Never expose service-role keys, Google secrets, database passwords or ingestion credentials. The frontend requires no custom server. Google sign-in is used only for writes; merely browsing does not sign users in.

## Branches and hosting

`frontend/main` contains the directory. `frontend/feedback-feature` contains the separate feedback prototype. Git cannot hold a branch named `frontend` alongside `frontend/feedback-feature`, so the original local branch was renamed to `frontend/main`. No remote branches were changed.

Cloudflare Pages remains the recommended free static host: production branch `frontend/main`, build `npm run build`, output `dist`, Node 24, and the two public environment variables. Add the deployed origin to Google/Supabase redirects. [Cloudflare limits](https://developers.cloudflare.com/pages/platform/limits/).

## Tests

Run `npm run build`, `npm run lint`, and `node --test tests/directory.test.mjs`. In an empty disposable PostgreSQL database, run `psql -v ON_ERROR_STOP=1 -d TEST_DATABASE -f tests/directory.sql`. This creates mock Supabase Auth, applies the actual scripts repeatedly, and tests public reads, preservation of rows/opt-outs/policies, Google-only visibility changes and denial of direct writes. Never run test fixtures on production. Live Google login requires configured credentials and a browser check.

## Search and visual design

Search directly joins `section` → `course` and `enrollment` → `member` through Supabase's table API. Inner joins return only sections with readable enrolled members, and RLS excludes opted-out members. Course code/title, semester, section and class-type filters run in the database. The UI shows up to 50 distinct sections and signals when to refine the search. Rosters query `enrollment` joined to `member` with pagination. Reading requires neither `directory_search` nor `directory_members` RPCs; Google privacy changes still use the existing privacy functions.

Bootstrap supplies responsive layouts, form controls, active navigation, button hover/press/focus transitions, and loading spinners, including reduced-motion support. The small theme overrides use the supplied PHM colors: navy `#040056` (RGB 4, 0, 86) and blue `#3133AB` (RGB 49, 51, 171), with white and neutral backgrounds. No Bootstrap JavaScript bundle is needed for these React-controlled interactions.

## Feedback feature branch

This branch adds a dedicated **Feedback** page in the main navigation. The page requires a Google session before course search and review controls are mounted. It searches the course catalog directly so historical courses can be reviewed even without current visible enrollments. Apply the same two SQL files in order; feedback table creation and permissions are included in them, with no additional integration script. Reviews are public and display without names. Google sign-in alone enables writing; no membership link, enrollment verification, completed-semester requirement, device tracking or fingerprint is used. One review per Google-authenticated Supabase account per course offering is stored; saving edits it, and deletion is author-only. A rating and text-length constraint remain for valid input.

Existing feedback from the previous prototype is preserved and associated with its Google account through the old account mapping when available. Unmapped legacy reviews remain readable but need administrator assistance to assign ownership. The public read function excludes author IDs; the database retains account ownership for edit/delete. Feedback publishes immediately. Directory opt-out hides contact details, not reviews; authors can delete reviews separately.

Run `node --test tests/feedback-ui.test.mjs` to check the Google-only page gate. Run `tests/feedback.sql` after `tests/directory.sql` in the disposable test database to verify public reads, Google writes without membership/enrollment, author-only changes, and data preservation on rerun.

The Feedback sign-in button remembers only the return page in sessionStorage for the OAuth round trip; it creates no visitor/device identifier. Section cards use Bootstrap stretched-link for full-card clicks and keyboard access, with a reduced-motion-aware hover lift. Member and review rows use contiguous alternating shaded blocks.

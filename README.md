# Class connections

This branch represents the frontend React + Bootstrap user facing application. Members can search for their classes and see a list of other members in those classes, as well as the contact information for those members.

Don't feel like publicly sharing your class schedule? Opt out of sharing with the privacy tab after signing in with your Illinois email.

Feel like leaving a review to help out your underclassmen? Feel free to check out what your peers think of your classes and post your own thoughts in the feedback tab.

## Run

Setup the `.env` with the variables in `.env.example`. The important variables include `SUPABASE_ENDPOINT` plus `SUPABASE_PUBLIC_KEY`.
On Node 24.3+ (or 26+) run:  
```Bash
npm ci
npm run dev
```

## Database scripts

Included are the setup scripts for creating the Supabase database.

1. `supabase_scripts/01_schema.sql`: Sets up database schema
2. `supabase_scripts/02_permissions.sql`: Sets up RLS on supabase tables

If your database is partially configured, running the scripts will not destroy any of the data already present in your database.

## Google and keys

Follow the [official Google setup guide](https://supabase.com/docs/guides/auth/social-sign-in/auth-google) to setup Google login with Supabase and on Cloud Console.


## Tests

Run `npm run build`, `npm run lint`, and `node --test tests/*.test.mjs`. In an empty disposable PostgreSQL database, run `psql -v ON_ERROR_STOP=1 -d TEST_DATABASE -f tests/directory.sql`. This creates mock Supabase Auth, applies the actual scripts repeatedly, and tests public reads, preservation of rows/opt-outs/policies, Google-only visibility changes and denial of direct writes.

### Authorize email/password ingestion

Ingestion continues to use `SUPABASE_PUBLIC_KEY`, `SUPABASE_EMAIL`, and `SUPABASE_PASSWORD` with `SUPABASE_ENDPOINT`. Apply `01_schema.sql` and `02_permissions.sql`, then run `03_authorize_ingestion.sql` once as database owner after replacing its email placeholder with the ingestion account's `SUPABASE_EMAIL`. No password belongs in SQL. The private `directory_private.ingestion_accounts` table stores authorized Auth user IDs. Reapplying the schema/permissions preserves that list.

Only listed accounts may insert/update the five source tables or read hidden members. All other signed-in users remain read-only on source tables. The authorization applies to every session of that account, so use the account intended for ingestion. Source-table deletion is not granted. Feedback retains its separate Google-only author rules. Run `tests/ingestion-permissions.sql` after the directory suite to verify ingestion writes, ordinary-user denial, and member privacy.


### Feedback across semesters

Feedback search returns one card per exact `course_code`, combining all stored semesters (for example, one CS 173 conversation). Selecting a course loads its offerings through a `course → semester` join and its sections through a `section → course` join in the frontend. Queries paginate so historical offerings and sections are not silently truncated. Only history already ingested into this database is available.

A searchable semester dropdown supports multiple selected semesters when filtering the stream and instructor cards. A new review chooses one semester, then one of that offering's sections. Changing the semester clears the section selection. Each review displays its semester, section, and instructor. Existing section reviews retain their original semester/section when edited; old unassigned reviews remain visible and may be assigned a section when updated.

Private feedback is read through the existing `feedback_list` RPC for each offering, joined with offering metadata in the frontend, and sorted into a single stream. The frontend computes instructor averages from all loaded reviews, including pages beyond the visible stream; these averages follow the semester filter. Review ownership and writes still use the existing database functions. No additional SQL migration is needed for cross-semester grouping. Fetching full review histories costs more requests for courses with many semesters/reviews; requests are limited to four concurrent offerings.

The consolidated local branch is `frontend`. The previous branch histories are retained as `archive/frontend-main` and `archive/frontend-feedback-feature`. The feedback branch already included the main frontend branch; consolidation preserves its implementation and the pending ingestion authorization changes. No remote branches are modified.

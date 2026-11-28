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

1. `supabase/01_schema.sql`: Sets up database schema
2. `supabase/02_permissions.sql`: Sets up RLS on supabase tables

If your database is partially configured, running the scripts will not destroy any of the data already present in your database.

## Google and keys

Follow the [official Google setup guide](https://supabase.com/docs/guides/auth/social-sign-in/auth-google) to setup Google login with Supabase and on Cloud Console.

## Branches and hosting

`frontend/main` contains the directory. `frontend/feedback-feature` contains the separate feedback prototype. Git cannot hold a branch named `frontend` alongside `frontend/feedback-feature`, so the original local branch was renamed to `frontend/main`. No remote branches were changed.

Cloudflare Pages remains the recommended free static host: production branch `frontend/main`, build `npm run build`, output `dist`, Node 24, and the two public environment variables. Add the deployed origin to Google/Supabase redirects. [Cloudflare limits](https://developers.cloudflare.com/pages/platform/limits/).

## Tests

Run `npm run build`, `npm run lint`, and `node --test tests/directory.test.mjs`. In an empty disposable PostgreSQL database, run `psql -v ON_ERROR_STOP=1 -d TEST_DATABASE -f tests/directory.sql`. This creates mock Supabase Auth, applies the actual scripts repeatedly, and tests public reads, preservation of rows/opt-outs/policies, Google-only visibility changes and denial of direct writes. Never run test fixtures on production. Live Google login requires configured credentials and a browser check.

## Search and visual design

Search directly joins `section` → `course` and `enrollment` → `member` through Supabase's table API. Inner joins return only sections with readable enrolled members, and RLS excludes opted-out members. Course code/title, semester, section and class-type filters run in the database. The UI shows up to 50 distinct sections and signals when to refine the search. Rosters query `enrollment` joined to `member` with pagination. Reading requires neither `directory_search` nor `directory_members` RPCs; Google privacy changes still use the existing privacy functions.

Bootstrap supplies responsive layouts, form controls, active navigation, button hover/press/focus transitions, and loading spinners, including reduced-motion support. The small theme overrides use the supplied PHM colors: navy `#040056` (RGB 4, 0, 86) and blue `#3133AB` (RGB 49, 51, 171), with white and neutral backgrounds. No Bootstrap JavaScript bundle is needed for these React-controlled interactions.

## Feedback feature branch

This branch adds a dedicated **Feedback** page in the main navigation. The page requires a Google session before course search and review controls are mounted. It searches the course catalog directly so historical courses can be reviewed even without current visible enrollments. Apply the same two SQL files in order; feedback table creation and permissions are included in them, with no additional integration script. Reviews are public and display without names. Google sign-in alone enables writing; no membership link, enrollment verification, completed-semester requirement, device tracking or fingerprint is used. One review per Google-authenticated Supabase account per section is stored; saving edits it, and deletion is author-only. Reviews are aggregated into one conversation for the selected course offering (class and semester). A rating and text-length constraint remain for valid input.

Existing feedback from the previous prototype is preserved and associated with its Google account through the old account mapping when available. Unmapped legacy reviews remain readable but need administrator assistance to assign ownership. The public read function excludes author IDs; the database retains account ownership for edit/delete. Feedback publishes immediately. Directory opt-out hides contact details, not reviews; authors can delete reviews separately.

Run `node --test tests/feedback-ui.test.mjs` to check the Google-only page gate. Run `tests/feedback.sql` after `tests/directory.sql` in the disposable test database to verify public reads, Google writes without membership/enrollment, author-only changes, and data preservation on rerun.

The Feedback sign-in button remembers only the return page in sessionStorage for the OAuth round trip; it creates no visitor/device identifier. Section cards use Bootstrap stretched-link for full-card clicks and keyboard access, with a reduced-motion-aware hover lift. Member and review rows use contiguous alternating shaded blocks.


### Section feedback and instructor summaries

Apply `supabase_scripts/01_schema.sql` and then `supabase_scripts/02_permissions.sql` before deploying this frontend. Both files are required: the feedback RPC arguments and returned columns changed. `feedback_save` now receives `selected_section`; `feedback_delete` receives `selected_review`. Deploy the SQL and frontend together because the previous frontend uses the old RPC arguments.

The schema adds nullable `section.instructor` text and `directory_private.feedback.section_id`. A composite foreign key ensures the feedback's section belongs to its course. New reviews require a valid section through the save function, and a unique index allows one review per author per section. Existing course-only reviews retain a null section and remain visible as “Section not recorded”; they do not affect instructor averages. When their author saves a section review for that course, it replaces their legacy unassigned review. No historical section is guessed.

`feedback_stats` computes averages and counts across all reviews in the selected course offering, independently of stream pagination. Instructor cards include known instructors with no reviews; missing instructor data is labeled in the stream. Fewer than five reviews are labeled “Early impressions.” These are experience ratings, not GPA or evidence of instructor causation. Co-teaching teams use a single combined instructor label. Matching is by the stored name/team, not a canonical professor identifier, and reflects the current section metadata.

The conversation supports selecting a section, adding, editing, deleting, and loading more reviews. Enrollment remains self-reported. The original private-table restrictions and Google-only writes remain in force.

Run the three SQL suites in order in an empty disposable PostgreSQL database: `tests/directory.sql`, `tests/feedback.sql`, `tests/feedback-sections.sql`. The section suite covers legacy preservation, section validation, multi-section uniqueness, reruns, private access, and averages beyond the first page.

The corresponding ingestion changes are in the `ingestion` worktree at `/Users/benlozzano/VS-Code-RSO/Capstone-PHM-ingestion`: the section model, Course Explorer parser, section upload payload, and course catalog pipeline now carry instructor information. Apply the schema first, then run `python -m pipelines.run_courses` from that checkout using the existing server-side ingestion credentials. This now fetches each catalog section, so a full catalog import makes substantially more API requests. Existing section IDs are preserved when instructors change. The live database and ingestion job have not been run as part of this source update.

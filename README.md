# Capstone-PHM

Sync PHM members from Google Sheets and member enrollments from emailed calendars
into Supabase. Fetch course and section metadata from UIUC Course Explorer.

## Configuration and setup

Operational defaults are centralized in `core/config.py`: table names, file paths,
Gmail lookback, campus timezone, sheet ID/range, OAuth scopes, API URLs, timeouts,
batch sizes, matching thresholds, and schema limits. Change those values in code
instead of passing table/semester arguments to scripts. SQL column names and API
payload field names remain part of their respective schemas.

Use Python 3.12 for the scheduled jobs. Install dependencies locally with:

```sh
python -m pip install -r requirements.txt
```

Keep credentials in the root `.env` (gitignored), or provide environment variables:

```dotenv
SUPABASE_ENDPOINT=https://your-project.supabase.co
SUPABASE_PUBLIC_KEY=your-public-key
SUPABASE_EMAIL=your-database-user-email
SUPABASE_PASSWORD=your-database-user-password
```

The email/password pair signs in before database writes. It may be omitted only
when the configured key already has the required access. The current public-key
and authenticated-user RLS setup needs both values for writes.

For local Google authorization, place OAuth client credentials at
`secrets/app_client_secrets.json`, then run:

```sh
python -m integrations.authorize_google
```

This creates `secrets/token.json` with Gmail, Sheets, and Calendar read scopes. A
previous Gmail-only token must be reauthorized with the additional scopes. Google
integrations use `GOOGLE_TOKEN_JSON` when set, otherwise the local token file.
`GOOGLE_SPREADSHEET_ID` and `GOOGLE_SPREADSHEET_RANGE` remain optional environment
overrides; the defaults are in `Config`.

## Daily and weekly jobs

```sh
python -m pipelines.run_daily
python -m pipelines.run_members
```

These commands **write to the database**; pipeline CLI arguments and preview modes
have been removed. To inspect without writing, call the integration/parser functions.

The daily job:

1. Captures one UTC run timestamp and determines the campus date.
2. Fetches the current semester's published session dates. Discovery is cached in
   memory for that date/process; each new daily job fetches fresh data.
3. Inserts the semester only if the year/season is missing. Existing semester IDs
   and dates are preserved.
4. Passes that exact `Semester` object to `run_calendar.run(semester, now=...)`.
5. Reads messages accepted by Gmail during the preceding two days (48 hours).
   The search uses epoch-second bounds, with a precise `internalDate` check for
   `[run time - lookback, run time)`. The email Date header is not used.
6. Resolves owners, parses current-semester calendars, fetches referenced sections,
   prints the results, then writes courses, sections, and enrollments in that order.

A day between semesters writes nothing and skips calendar ingestion. Semester
lookup uses published full-term session `1` dates, or the earliest/latest session
range if no full term exists. The final date includes the whole day. Winter uses
Course Explorer's ending-year convention: Winter 2027 spans December 2026–January
2027. No semester database rows are updated or deleted automatically.

The weekly member job reads the contact sheet and updates/inserts members using
the existing three-of-four matching rule. The sheet has a header row; columns A–E
are first name, last name, grade level, email, and phone number.

Other entry points:

```sh
python -m pipelines.run_semester  # discover and insert the active semester only
python -m pipelines.run_calendar  # same orchestration as run_daily
python -m pipelines.run_courses   # discover semester and ingest its full catalog
```

The full course catalog remains an explicit separate operation; the daily job
only resolves courses/sections referenced by current member calendars.

## GitHub Actions

- `.github/workflows/daily-update.yml`: daily at **06:00 UTC**.
- `.github/workflows/weekly-members.yml`: Mondays at **05:00 UTC**.

Both support manual `workflow_dispatch`, use read-only repository permissions,
and share a concurrency group with running-job cancellation disabled so database
jobs do not run concurrently. Dependencies are cached; OAuth credentials are not
written into the checkout or cached as artifacts.

Add these repository Actions secrets:

- `SUPABASE_ENDPOINT`
- `SUPABASE_PUBLIC_KEY`
- `SUPABASE_EMAIL`
- `SUPABASE_PASSWORD`
- `GOOGLE_TOKEN_JSON`: the complete contents of the authorized `secrets/token.json`.

The Google account needs access to the Gmail mailbox and contact sheet. These
workflows cannot perform an interactive OAuth sign-in; create the token locally
first. Secrets are exposed to the pipeline step through environment variables.

Push the workflows and code to the default branch to enable scheduled runs.
GitHub may delay scheduled jobs; the times are scheduled start times rather than
guaranteed execution times. See [GitHub's scheduling documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).
Cron expressions and runner settings must live in workflow YAML because GitHub
reads them before Python executes; application defaults live in `Config`.

Daily windows overlap intentionally. Duplicate checks make reruns safe for
unchanged records. A failure lasting more than the configured lookback can leave
older mail unprocessed; temporarily increasing `Config.GMAIL_LOOKBACK_DAYS` allows
a backfill. Messages skipped for unknown members are reconsidered only while they
remain inside that window, even if the weekly member sync later adds their owners.

## Parsing and database behavior

Email bodies use `<last_name>, <first_name> <semester name> - <ignored>`.
Owner lookup first matches copied email addresses in CC/body against members.
Otherwise, exact surname and classification/grade level (ignoring case and outer
whitespace) narrow the candidates, and first-name similarity chooses among them.
Missing or ambiguous owners are logged and skipped. Emails for a semester other
than the discovered current semester are also skipped.

Only `.ics`/`text/calendar` attachments are accepted. Calendar summaries use their
last three tokens as subject, course number, and section. Calendars are grouped by
member and the supplied semester before deduplication. Course Explorer supplies
canonical course names, section types, and locations, with per-run caching. Missing
courses/sections (404s or unlisted sections) are skipped and logged; other API errors
fail the job so they remain visible.

The relational schema is mapped explicitly:

| Table | Identity and matching |
| --- | --- |
| `member` | Generated `unique_id`; updates when three of first name, last name, email, and phone match. Grade level updates but does not determine identity. |
| `semester` | Existing text `unique_id`, matched by year/season; insert only. |
| `course` | Generated `course_id`; unique `(course_code, semester_id)`. |
| `section` | Generated `section_id`; unique `(course_id, section_name)`. |
| `enrollment` | Composite `(member_id, section_id)`; timestamp on insertion. |

`Enrollment` contains a member and section; its course is `enrollment.section.course`.
A lecture and discussion produce separate enrollments. Course title and section
location/type changes preserve existing IDs. Existing enrollment pairs, including
their timestamps, stay unchanged. No automatic deletion is performed. Writes are
sequential, not a transaction across the whole pipeline; a failure can leave earlier
writes applied, and reruns use read-before-write matching to resume safely.

All DB connections and queries live in `core/db.py`. `upload_courses` and
`upload_sections` return mappings for existing and newly generated IDs;
`upload_enrollments` returns newly inserted records. The generic `upload_data`
helper remains available for member synchronization and other simple tables.

## Layout

- `core/`: config, shared models, database helpers, matching rules.
- `integrations/`: Google APIs, OAuth loading, Course Explorer, semester scraping.
- `parsers/`: email, calendar, contact, and semester parsing.
- `pipelines/`: daily orchestration and standalone jobs.
- `data/`, `secrets/`: gitignored local data and credentials.
- `semester_fetch.py`: compatibility entry point for semester discovery.
- `tests/`: existing manual database check; no unit tests added.

## Design Choices

- Member equality is determined by 3 matching columns: very rare instances + secretary misinput could really mess this up

- Discussion parser rules may not accurately reflect

- Secrets pushed as well to branch, its fine since private repo, but can never publisize this repo
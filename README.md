# Capstone-PHM

Fetch PHM members from Google Sheets and class calendars from Gmail, then write
parsed rows to Supabase.

## Layout

- `core/models.py`: shared dataclasses.
- `core/db.py`: all Supabase connections, authentication, reads, and writes.
- `core/matching_rules.py`: default and table-specific row matching rules.
- `integrations/`: Gmail, Sheets, Calendar, and Course Explorer API access.
- `course_fetch.py`: compatibility entry point for Course Explorer functions.
- `parsers/`: raw email, sheet, and calendar data converted to shared models.
- `pipelines/`: executable member and calendar orchestrators.
- `data/` and `secrets/`: gitignored local data and Google credentials.
- `.github/workflows/`: reserved for GitHub Actions; no schedule is configured yet.
- `tests/`: existing manual database check; no unit tests yet.

## Setup

Use Python 3.10 or newer. From the project root:

```sh
python -m pip install -r requirements.txt
```

Set these variables in the root `.env` (already gitignored):

```dotenv
SUPABASE_ENDPOINT=https://your-project.supabase.co
SUPABASE_PUBLIC_KEY=your-public-key
SUPABASE_EMAIL=your-database-user-email
SUPABASE_PASSWORD=your-database-user-password
GOOGLE_SPREADSHEET_ID=your-contact-sheet-id
GOOGLE_SPREADSHEET_RANGE=A:G
```

The email/password pair is optional if the configured key already has insert
permissions. Otherwise, writes sign in using that pair before inserting. Supabase
errors propagate to the runner so failed jobs exit unsuccessfully.

Place Google OAuth client credentials at `secrets/app_client_secrets.json`. Run
`python -m integrations.authorize_google` locally to create `secrets/token.json`.
The token needs Gmail, Sheets, and Calendar read scopes. If your existing token
only has Gmail access, remove it and run authorization again. For unattended
jobs, provision the authorized token and environment variables as secrets first.

The contact sheet's first row is a header. Columns A–E are first name, last name,
grade level, email, and phone number. Blank rows are skipped; missing emails fail
with a row number. The original spreadsheet ID remains the default.

## Current semester

```sh
python -m pipelines.run_semester
```

This pipeline uses the HTML session-date approach from `semester_fetch.py` to
identify the active semester and insert it into `semester` only if missing.
Existing rows are matched by year/season and never updated or deleted. New IDs
use `Fall 2026`-style labels. A conflicting ID stops the insert.

```sh
python -m pipelines.run_semester --dry-run
python -m pipelines.run_semester --date 2026-11-23 --dry-run
```

Unlike the preview-by-default course/calendar runners, this pipeline writes by
default; `--dry-run` performs no database access. Today's date is determined in
`America/Chicago`, the campus timezone; `--date` allows a repeatable override.
It uses published full-term session `1` dates, or the earliest/latest session dates
if no full-term entry exists. The final date includes the whole day. If no term
contains the selected date, it reports no active semester and writes nothing.
Winter uses Course Explorer's ending-year convention: Winter 2027 spans December
2026–January 2027. HTTP errors other than missing pages and malformed date pages
are surfaced rather than guessed. Existing semester data remains unchanged.

## Run

Preview parsed records (these commands still fetch live source data):

```sh
python -m pipelines.run_members
python -m pipelines.run_calendar --semester "Fall 2026"
python -m pipelines.run_courses --semester "Fall 2026"
```

Write records after selecting tables matching the payloads:

```sh
python -m pipelines.run_members --table member
python -m pipelines.run_courses --semester "Fall 2026" --table course
python -m pipelines.run_calendar --semester "Fall 2026" \
  --table enrollment --courses-table course --sections-table section
```

The code targets the revised relational schema:

- `member`: generated `unique_id`, names, grade level, unique email, and phone number.
- `semester`: existing text `unique_id`, year, season, and start/end dates. Its data is
  read by course/calendar pipelines; the semester pipeline only adds missing rows.
  No existing semester rows are replaced or recreated.
- `course`: generated integer `course_id`, `course_code` (such as `CS 173`),
  `course_name`, and `semester_id`. Matching uses `(course_code, semester_id)`.
- `section`: generated integer `section_id`, `course_id`, `section_name`, `type`,
  and `location`. Matching uses `(course_id, section_name)`.
- `enrollment`: `member_id`, `section_id`, and `last_updated`. The primary key is
  `(member_id, section_id)`; there is no enrollment `unique_id`.

Catalog ingestion supports the same course code across semesters and identical
course titles across different codes. Generated IDs are read back from insert
responses and reused for foreign keys. Title, type, and location updates preserve
existing IDs. All writers read first, skip unchanged records, and deduplicate inputs.

`run_courses` enumerates subjects and course listings without fetching every section.
`run_calendar` queries Course Explorer only for section codes found in member
calendars. Metadata and section responses are cached within each run and refreshed
on the next. API meeting types populate `Section.type`, including lecture,
discussion, and laboratory. Multiple types are joined with ` / `, and an absent
type becomes `unknown`. Multiple meeting locations are joined with `; `, and an
absent location becomes `TBA`. Types are not guessed from section lettering. A course/section returning 404 or
an unlisted section is logged and skipped without stopping other enrollments.
404 results are cached for the run. Other API failures still surface as errors.

Models use `Enrollment(member, section)`, with the course available through
`enrollment.section.course`. Members loaded from the database retain their
`unique_id`; sheet members have no ID until inserted. Calendar-only parsing can
produce sections with type `unknown`; the main pipeline enriches them from the API.
A member taking a lecture and a discussion has two enrollment rows. Repeated
meetings and duplicate attachments do not add duplicates.

Both catalog and calendar runners print before writing and preview only unless
`--table` is supplied. Calendar writes occur in course → section → enrollment order.
Enrollment inserts use actual member and section IDs and a UTC `last_updated`.
Existing enrollment pairs are left unchanged, including their timestamps. Missing
pairs are not deleted automatically when a calendar changes.

`semester_id` is read from the preserved semester row's `unique_id`. An explicit
`--semester-id "YOUR_DATABASE_KEY"` overrides this for a single semester. Without
an override, calendar runs can resolve each email's semester separately.
The removed `--member-email-column` option is no longer needed: enrollment writes
use `member_id` and `section_id` directly.

Calendar runs fetch `.ics`/`text/calendar` attachments from all senders, including
external automated senders. Summary parsing uses the final three tokens as subject,
course number, and section. Calendars are grouped by member and semester. The
contact sheet is not required for calendar runs.

Calendar email bodies use `<last_name>, <first_name> <semester name> - <ignored>`;
for example, `Lozzano, Ben Fall 2026 - Urbana-Champaign Schedule`. The suffix is
ignored. Plain text and HTML bodies are supported, including external body parts.

The runner loads the `member` database table once.
It first matches addresses from the Cc header or email body (including HTML mailto
links) against database member emails. A unique email match wins regardless of the
name or classification. If no email matches, the body must contain a value such as
`Classification: Junior` (bold labels are supported). Candidates must match both
last name and grade level exactly, ignoring case and surrounding whitespace only.
Only first names are fuzzy matched within that candidate group, allowing nicknames.
A single surname/grade candidate is accepted; multiple candidates are ranked by
first-name similarity and require a 0.05 lead. No full-name similarity cutoff is
used. Missing owner information, unmatched owners, or ambiguous matches skip that email's
calendars with a message on stderr; the pipeline continues with the other emails.

`--semester` controls the Gmail search window only. Each email's extracted semester
is looked up in the `semester` table and supplies the date range for its calendar.
The matched database `Member` is attached to each section-level enrollment.
Semester metadata is carried by each enrollment's section's course.

Before writing, the helper reads every page of the destination table ordered by
`unique_id`. Member rows match when at least three of `first_name`, `last_name`,
`email`, and `phone_number` are exactly equal. Grade level does not affect matching,
but is updated along with any other changed input fields. Sheet order does not
matter. Existing IDs are preserved; rows absent from the sheet are not deleted.
Ambiguous matches stop the batch before any writes. Repeated input rows are also
compared against the planned batch; later input values take precedence for a match.

Tables using the generic writer default to equality across every supplied data
column except the primary key. Database-only columns/defaults are not compared. Identical rows are
skipped; different rows are inserted. Courses, sections, and enrollments use their
schema-specific helpers rather than the generic writer.

For the generic member writer, new records omit the primary key so the database allocates it. Tables must have an
auto-generated integer `unique_id` with its sequence ahead of existing IDs (or
configure a different primary key in their rules). No existing IDs are renumbered.
The authenticated account must be able to read all relevant rows as well as write
them. These sequential writes are intended for one client; they are not a transaction,
so a database error can leave earlier writes in the batch applied.

`CalendarManager.get_events` also supports direct Google Calendar reads, with
`CalendarParser.parse_events` converting the result. The existing pipeline keeps
using emailed calendars. Direct API reads require timezone-aware semester dates.

## Database helper

```python
from core.db import DB_Manager

rows = DB_Manager.upload_data(payload, "your_table")
```

`payload` can be a dictionary, dataclass, or list of either. Dates become ISO
strings and an empty list performs no request. Nested dataclasses become nested
JSON; relational foreign keys must be mapped explicitly by the caller. The
helper returns only inserted or updated rows; unchanged rows are omitted. It lets
authentication or database errors surface. Leave the primary key out of payloads.

`TABLE_RULES` in `core/matching_rules.py` maps table names to `MatchingRules`
objects. Unlisted tables use `DEFAULT_RULES`. The member runner explicitly supplies
`MEMBER_RULES` so it works with whichever table name you pass:

```python
from core.matching_rules import MEMBER_RULES

rows = DB_Manager.upload_data(members, "your_member_table", rules=MEMBER_RULES)
```

Configure `columns`, `minimum_matches`, and `primary_key` on a `MatchingRules`
object when another table needs custom equality rules.

Use `upload_courses`, `upload_sections`, and `upload_enrollments` for the relational
pipeline. The first two return mappings containing both existing and newly generated
IDs. `upload_enrollments` returns only newly inserted pairs.

The existing manual connection check can be run with
`python -m tests.check_db_connection`. It reads the semester table without writing.

## Design Choices

- Member equality is determined by 3 matching columns: very rare instances + secretary misinput could really mess this up

- Discussion parser rules may not accurately reflect discussion sections (edge cases break maybe)

- The semester parsing pipeline follows strict syntax and matching criteria that might change with the website coursexplorer
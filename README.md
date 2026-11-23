# Capstone-PHM

Fetch PHM members from Google Sheets and class calendars from Gmail, then write
parsed rows to Supabase.

## Layout

- `core/models.py`: shared dataclasses.
- `core/db.py`: all Supabase connections, authentication, reads, and writes.
- `integrations/`: Gmail, Sheets, and Calendar API access and Google authorization.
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

## Run

Preview parsed records (these commands still fetch live source data):

```sh
python -m pipelines.run_members
python -m pipelines.run_calendar --semester "Fall 2026"
```

Write records after selecting tables matching the payloads:

```sh
python -m pipelines.run_members --table YOUR_MEMBER_TABLE
python -m pipelines.run_calendar --semester "Fall 2026" \
  --table YOUR_ENROLLMENT_TABLE --member-email-column YOUR_EMAIL_COLUMN
```

The member table must accept `first_name`, `last_name`, `email`, `grade_level`, and
`phone_number`. The enrollment table must accept `location`, `subject`,
`course_num`, `section`, and the specified member email column. Table schemas are
not defined in this repository: if your database uses member IDs, different
column names, or college start years instead of grade levels, map those fields
before uploading. No schema migrations are performed.

Calendar runs read dates from the existing `semester` table using `season` and
`year` and parse `.ics`/`text/calendar` attachments from all senders, including
external automated senders. Calendar runs do not require the contact sheet.
Every parsed occurrence is retained, including repeats across attachments.
Summary parsing keeps the original behavior of excluding the final summary
token; course numbers are converted to integers.

Member attribution is left unset (`None`) because the automated sender does not
identify the calendar owner. A caller can still pass a `Member` to
`CalendarParser.parse_calendar`; the runner leaves that mapping for later.
When `--member-email-column` is supplied, unattributed rows contain `null` in that
column; the destination must allow it or ownership must be mapped before writing.
Writes are inserts: running a pipeline again can create duplicates or hit unique
constraints. No upsert key is assumed.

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
helper returns inserted rows and lets authentication or database errors surface.

The existing manual connection check can be run with
`python -m tests.check_db_connection`. It reads the semester table without writing.

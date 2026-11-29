# Capstone-PHM

This project is an effort to setup a database of the classes that PHM members have taken and are taking in order to facilitate group project finding for active members and also data analysis capabilities for exec members.

## Configuration and setup

Use Python 3.12 for the scheduled jobs. Install dependencies locally with:

```sh
python -m pip install -r requirements.txt
```

Keep credentials in the root `.env` file.

For local Google authorization, place OAuth client credentials at
`secrets/app_client_secrets.json`, then run:

```sh
python -m setup_and_util_scripts.authorize_google
```

This creates `secrets/token.json` with Gmail, Sheets, and Calendar read scopes. 

To use this application as a Github Actions script, take the specified fields from the token.json file and add them as .env variables. Alternatively, you can instead run the setup script once you have all your local `.env` variables with:

```sh
python -m setup_and_util_scripts.github-actions-setup <your_ghub_username/your_ghub_repo>
```

## Daily and weekly jobs

```sh
python -m pipelines.run_daily
python -m pipelines.run_members
```

These commands **write to the database**. Don't put in database credentials if you would like to test a dry run.

Other entry points:

```sh
python -m pipelines.run_semester  # discover and insert the active semester only
python -m pipelines.run_calendar  # same as daily run but without semester discovery
python -m pipelines.run_courses   # discover semester and ingest UIUC full course catalog
```

Full section level information is only inputted as member data is ingested in order to save storage while also allowing for courses with 0 PHM members to exist.

## GitHub Actions

- `.github/workflows/daily-update.yml`: daily at **06:00 UTC**.
- `.github/workflows/weekly-members.yml`: Mondays at **05:00 UTC**.

Both support manual `workflow_dispatch`, use read-only repository permissions,
and share a concurrency group with running-job cancellation disabled so database
jobs do not run concurrently. Dependencies are cached; OAuth credentials are not
written into the checkout or cached as artifacts.

Add all .env secrets into the repository Actions secrets to run the script.

## Layout

- `core/`: config, shared models, database helpers, matching rules.
- `integrations/`: Google APIs, OAuth loading, Course Explorer, semester scraping.
- `parsers/`: email, calendar, contact, and semester parsing.
- `pipelines/`: daily orchestration and standalone jobs.
- `data/`, `secrets/`: gitignored local data and credentials.
- `semester_fetch.py`: compatibility entry point for semester discovery.
- `tests/`: existing manual database check; no unit tests added.

## Design Choices

This section exists to provide some insights into some design choices that may become relevant later when things change and debugging is required to get the application functional again. These choices are the following: 

- Member equality is determined by 3 matching columns: very rare instances + secretary misinput could really mess this up

- Discussion parser rules may not accurately reflect


### Section instructors

Apply the frontend branch's updated `supabase_scripts/01_schema.sql` and `02_permissions.sql` before running this version. `public.section.instructor` is nullable text. Course Explorer instructor names are deduplicated and sorted; co-teaching teams are stored together, separated by semicolons. Missing/staff-only data becomes null. Section uploads preserve existing IDs while updating instructor metadata.

`python -m pipelines.run_courses` imports only the semester's course catalog. Sections and instructors are fetched during `python -m pipelines.run_calendar` (also invoked by `run_daily`): each section matched from a member's calendar is resolved through Course Explorer, then uploaded with its instructor before enrollments are saved. Only matched sections are fetched; the catalog job does not require sections to be available. Use server-side ingestion credentials with write access; browser credentials do not have source-table write permission under the frontend permission script.

Run `python -m unittest tests.test_instructors` to verify instructor parsing, section upload payloads, and catalog-only uploads and calendar-to-section integration. These tests mock external services and do not write to Supabase.


### Ingestion database credentials

Ingestion uses `SUPABASE_ENDPOINT`, `SUPABASE_PUBLIC_KEY`, `SUPABASE_EMAIL`, and `SUPABASE_PASSWORD` in `.env` or the process environment. Both GitHub Actions workflows use these same repository secrets. No backend secret key is required. Restart Python after changing credentials.

The email/password must belong to a Supabase Auth user explicitly authorized for ingestion. Apply the frontend's `01_schema.sql` and `02_permissions.sql`, then run its `03_authorize_ingestion.sql` in the Supabase SQL editor after replacing the email placeholder with `SUPABASE_EMAIL`. This adds that user's ID to a private allowlist; RLS permits only listed accounts to insert/update source records and read hidden members. Ordinary website users cannot write source tables. Password sign-in alone does not grant write access to every account.

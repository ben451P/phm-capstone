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

## Scheduled jobs

```sh
python -m pipelines.run_daily
python -m pipelines.run_members
python -m pipelines.run_monthly_courses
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
- `.github/workflows/monthly-courses.yml`: first day of each month at **07:17 UTC**.

All three support manual `workflow_dispatch`, use read-only repository permissions,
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
- `tests/`: mocked ingestion unit tests and manual database checks.

## Design Choices

This section exists to provide some insights into some design choices that may become relevant later when things change and debugging is required to get the application functional again. These choices are the following: 

- Member equality is determined by 3 matching columns: very rare instances + secretary misinput could really mess this up

- Discussion parser rules may not accurately reflect

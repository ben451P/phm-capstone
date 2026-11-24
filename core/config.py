from pathlib import Path


class Config:
    ROOT = Path(__file__).resolve().parents[1]
    ENV_PATH = ROOT / ".env"
    GOOGLE_TOKEN_PATH = ROOT / "secrets/token.json"
    GOOGLE_CLIENT_PATH = ROOT / "secrets/app_client_secrets.json"

    MEMBER_TABLE = "member"
    SEMESTER_TABLE = "semester"
    COURSE_TABLE = "course"
    SECTION_TABLE = "section"
    ENROLLMENT_TABLE = "enrollment"
    DB_PAGE_SIZE = 500
    DB_BATCH_SIZE = 500

    CAMPUS_TIMEZONE = "America/Chicago"
    GMAIL_LOOKBACK_DAYS = 2
    GMAIL_PAGE_SIZE = 500
    GMAIL_USER_ID = "me"
    GOOGLE_CALENDAR_ID = "primary"
    GOOGLE_TOKEN_URI = "https://oauth2.googleapis.com/token"
    GMAIL_SCOPES = ("https://www.googleapis.com/auth/gmail.readonly",)
    SHEETS_SCOPES = ("https://www.googleapis.com/auth/spreadsheets.readonly",)
    CALENDAR_SCOPES = ("https://www.googleapis.com/auth/calendar.readonly",)
    GOOGLE_SCOPES = GMAIL_SCOPES + SHEETS_SCOPES + CALENDAR_SCOPES
    SPREADSHEET_ID = "1KoQE_J6OEkfvVAdfsO2Cy7JdIHNRvZykdYMCdMPKJ44"
    SPREADSHEET_RANGE = "A:G"

    COURSE_EXPLORER_URL = "https://courses.illinois.edu/cisapp/explorer/schedule"
    SEMESTER_SCHEDULE_URL = "https://courses.illinois.edu/schedule"
    COURSE_HTTP_TIMEOUT = 20
    SEMESTER_HTTP_TIMEOUT = 15
    HTTP_USER_AGENT = "Mozilla/5.0"
    SEASONS = ("spring", "summer", "fall", "winter")
    FULL_TERM_SESSION = "1"
    UNKNOWN_LOCATION = "No location specified"
    API_UNKNOWN_LOCATION = "TBA"
    UNKNOWN_SECTION_TYPE = "unknown"
    MEMBER_MATCH_COLUMNS = ("first_name", "last_name", "email", "phone_number")
    MEMBER_MINIMUM_MATCHES = 3
    FIRST_NAME_MATCH_MARGIN = 0.05

    # Schema limits, not truncation rules.
    SEMESTER_ID_LENGTH = 20
    COURSE_CODE_LENGTH = 20
    COURSE_NAME_LENGTH = 255
    SECTION_NAME_LENGTH = 20
    SECTION_TYPE_LENGTH = 50

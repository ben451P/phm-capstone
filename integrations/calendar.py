from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from core.models import Semester

class CalendarManager:
    @staticmethod
    def get_events(semester: Semester, calendar_id: str = "primary") -> list[dict]:
        """Fetch raw Google Calendar events. Semester dates must include a timezone."""
        if semester.start_date.utcoffset() is None or semester.end_date.utcoffset() is None:
            raise ValueError("Google Calendar requires timezone-aware semester dates")
        token_path = Path(__file__).resolve().parents[1] / "secrets/token.json"
        creds = Credentials.from_authorized_user_file(
            str(token_path), ["https://www.googleapis.com/auth/calendar.readonly"]
        )
        service = build("calendar", "v3", credentials=creds)
        events, token = [], None
        while True:
            result = service.events().list(
                calendarId=calendar_id,
                timeMin=semester.start_date.isoformat(),
                timeMax=semester.end_date.isoformat(),
                singleEvents=True, pageToken=token
            ).execute()
            events.extend(result.get("items", []))
            token = result.get("nextPageToken")
            if not token:
                return events

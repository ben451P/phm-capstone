from googleapiclient.discovery import build

from core.config import Config
from core.models import Semester
from integrations.google_auth import get_credentials

class CalendarManager:
    @staticmethod
    def get_events(semester: Semester, calendar_id: str = Config.GOOGLE_CALENDAR_ID) -> list[dict]:
        """Fetch raw Google Calendar events. Semester dates must include a timezone."""
        if semester.start_date.utcoffset() is None or semester.end_date.utcoffset() is None:
            raise ValueError("Google Calendar requires timezone-aware semester dates")
        creds = get_credentials(Config.CALENDAR_SCOPES)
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

from datetime import date, datetime, time

from core.config import Config
from core.models import Semester

class SemesterParser:
    @staticmethod
    def parse_sessions(year: int, season: str, sessions: list[dict]) -> Semester:
        if not sessions:
            raise ValueError(f"No sessions for {season} {year}")
        full_term = [session for session in sessions if session["session"] == Config.FULL_TERM_SESSION]
        ranges = full_term or sessions
        dates = [(date.fromisoformat(session["start_date"]), date.fromisoformat(session["end_date"]))
                 for session in ranges]
        if any(end < start for start, end in dates):
            raise ValueError("Session end date precedes its start date")
        return Semester(
            year=year,
            season=season.lower(),
            start_date=datetime.combine(min(start for start, _ in dates), time.min),
            end_date=datetime.combine(max(end for _, end in dates), time.max)
        )

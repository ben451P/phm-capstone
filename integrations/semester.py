import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from core.config import Config

BASE_URL = Config.SEMESTER_SCHEDULE_URL


def get_semester_sessions(year: int, semester: str) -> list[dict]:
    """Read published session dates, using Course Explorer's URL year convention."""
    semester = semester.lower()
    if semester not in Config.SEASONS:
        raise ValueError(f"Invalid semester: {semester}")
    response = requests.get(
        f"{BASE_URL}/{year}/{semester}",
        headers={"User-Agent": Config.HTTP_USER_AGENT}, timeout=Config.SEMESTER_HTTP_TIMEOUT
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    heading = soup.find("h1")
    heading_text = heading.get_text(" ", strip=True) if heading else ""
    expected = f"{semester.title()} {year}"
    if semester == "winter":
        expected = f"Winter {year - 1}-{year}"
    if not re.match(rf"^{re.escape(expected)}(?:\s|$)", heading_text.replace("–", "-")):
        raise ValueError(f"Unexpected semester page: {response.url}")

    # All session ranges appear in the page's session selector, so one request
    # covers full terms and summer's additional part-of-term codes.
    pattern = (
        r"Part of Term\s+([A-Za-z0-9]+)\s*(?:\([^)]*\)\s*)?"
        r"([A-Za-z]{3}\s+\d{1,2})\s*[-–—]\s*"
        r"([A-Za-z]{3}\s+\d{1,2})"
    )
    results = {}
    for match in re.finditer(pattern, soup.get_text(" ", strip=True)):
        session, start_text, end_text = match.groups()
        start = datetime.strptime(f"{start_text} {year}", "%b %d %Y").date()
        end = datetime.strptime(f"{end_text} {year}", "%b %d %Y").date()
        if end < start:
            if semester == "winter":
                start = start.replace(year=year - 1)
            else:
                end = end.replace(year=year + 1)
        row = {"session": session, "start_date": start.isoformat(), "end_date": end.isoformat()}
        if session in results and results[session] != row:
            raise ValueError(f"Conflicting date ranges for session {session}")
        results[session] = row
    if not results:
        raise ValueError(f"No session date ranges found for {semester} {year}")
    return list(results.values())


def get_current_semester(today: date | None = None):
    from parsers.semester_parser import SemesterParser

    if today is None:
        today = datetime.now(ZoneInfo(Config.CAMPUS_TIMEZONE)).date()
    winter_year = today.year + 1 if today.month >= 7 else today.year
    candidates = [(today.year, "spring"), (today.year, "summer"),
                  (today.year, "fall"), (winter_year, "winter")]
    # Try the likely term first, but confirm using actual dates, not the month.
    likely = "winter" if today.month == 1 else "spring" if today.month < 5 else "summer" if today.month < 8 else "fall"
    candidates.sort(key=lambda item: item[1] != likely)
    for year, season in candidates:
        try:
            sessions = get_semester_sessions(year, season)
        except requests.HTTPError as error:
            if error.response is not None and error.response.status_code == 404:
                continue
            raise
        semester = SemesterParser.parse_sessions(year, season, sessions)
        if semester.start_date.date() <= today <= semester.end_date.date():
            return semester
    return None

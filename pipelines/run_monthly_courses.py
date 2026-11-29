"""Refresh the current term and the next two course catalogs."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests

from core.config import Config
from core.db import DB_Manager
from integrations.course_explorer import fetch_xml
from integrations.semester import get_current_semester, get_semester_sessions
from parsers.semester_parser import SemesterParser
from pipelines import run_courses


def next_term(year: int, season: str) -> tuple[int, str]:
    # Winter's API year is the January year: Fall 2026 -> Winter 2027.
    order = ("winter", "spring", "summer", "fall")
    index = order.index(season)
    return (year + 1, "winter") if season == "fall" else (year, order[index + 1])


def run(today: date | None = None):
    if today is None:
        today = datetime.now(ZoneInfo(Config.CAMPUS_TIMEZONE)).date()
    current = get_current_semester(today)
    if current is not None:
        year, season = current.year, current.season
    else:
        # Between teaching sessions, start with the upcoming term instead of
        # skipping the monthly refresh. Active terms always use published dates.
        season = ("spring" if today.month < 5 else "summer" if today.month < 8
                  else "fall" if today.month < 12 else "winter")
        year = today.year + (season == "winter")
        print(f"Between semesters; starting with {season.title()} {year}")

    results = {}
    for _ in range(3):
        name = f"{season.title()} {year}"
        # Only a missing term endpoint means unpublished. Subject-level errors,
        # invalid dates, authentication failures and server errors must fail.
        try:
            fetch_xml(f"{Config.COURSE_EXPLORER_URL}/{year}/{season}.xml")
        except requests.HTTPError as error:
            if error.response is None or error.response.status_code != 404:
                raise
            if current is not None and (year, season) == (current.year, current.season):
                raise
            print(f"Skipping {name}: catalog not published; will retry next run")
            year, season = next_term(year, season)
            continue

        semester = current if current is not None and (year, season) == (current.year, current.season) else None
        if semester is None:
            try:
                sessions = get_semester_sessions(year, season)
            except requests.HTTPError as error:
                if error.response is None or error.response.status_code != 404:
                    raise
                print(f"Skipping {name}: semester dates not published; will retry next run")
                year, season = next_term(year, season)
                continue
            semester = SemesterParser.parse_sessions(year, season, sessions)
        DB_Manager.add_semester_if_missing(semester)
        results[name] = run_courses.run(semester)
        year, season = next_term(year, season)
    print(f"Refreshed {len(results)} semester catalogs")
    return results


def main():
    run()


if __name__ == "__main__":
    main()

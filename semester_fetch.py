
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime


BASE_URL = "https://courses.illinois.edu/schedule"


def get_semester_sessions(year: int, semester: str) -> list[dict]:
    """
    Retrieve UIUC semester session dates from Course Explorer.

    Returns a list of dictionaries containing:
        session, start_date, end_date

    Dates are ISO 8601 strings: YYYY-MM-DD.
    """
    semester = semester.lower()
    if semester not in {"spring", "summer", "fall", "winter"}:
        raise ValueError(f"Invalid semester: {semester}")

    # Standard sessions for spring/fall.
    # Summer/winter can use different part-of-term codes.
    sessions = ["1", "A", "B"]

    results = []

    with requests.Session() as client:
        client.headers.update({
            "User-Agent": "Mozilla/5.0"
        })

        for session in sessions:
            url = f"{BASE_URL}/{year}/{semester}"

            response = client.get(
                url,
                params={"sess": session},
                timeout=15
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "html.parser")

            # Confirm that the correct semester was returned
            heading = soup.find("h1")
            expected = f"{semester.title()} {year}"

            if not heading or expected not in heading.get_text(" ", strip=True):
                raise ValueError(f"Unexpected semester page: {response.url}")

            text = soup.get_text(" ", strip=True)

            # Match: Part of Term A Aug 24-Oct 16
            pattern = (
                rf"Part of Term\s+{re.escape(session)}\s+"
                r"([A-Za-z]{3}\s+\d{1,2})\s*[-–]\s*"
                r"([A-Za-z]{3}\s+\d{1,2})"
            )

            match = re.search(pattern, text)

            if not match:
                print(f"No date range found for session {session}")
                continue

            start = datetime.strptime(
                f"{match.group(1)} {year}", "%b %d %Y"
            ).date()

            end = datetime.strptime(
                f"{match.group(2)} {year}", "%b %d %Y"
            ).date()

            # Handle sessions that cross calendar years
            if end < start:
                end = end.replace(year=end.year + 1)

            results.append({
                "session": session,
                "start_date": start.isoformat(),
                "end_date": end.isoformat()
            })

    return results


if __name__ == "__main__":
    sessions = get_semester_sessions(2026, "fall")

    for session in sessions:
        print(session)

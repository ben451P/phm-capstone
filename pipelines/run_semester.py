from datetime import date, datetime
from functools import lru_cache
import json
from zoneinfo import ZoneInfo

from core.config import Config
from core.db import DB_Manager
from core.models import Semester
from integrations.semester import get_current_semester


@lru_cache(maxsize=1)
def _fetch_semester(today: date) -> Semester | None:
    """Cache discovery for this process/date; each daily job starts fresh."""
    return get_current_semester(today)


def run(today: date | None = None) -> Semester | None:
    if today is None:
        today = datetime.now(ZoneInfo(Config.CAMPUS_TIMEZONE)).date()
    semester = _fetch_semester(today)
    if semester is None:
        print("No active semester found; nothing written")
        return None
    print(json.dumps(DB_Manager._serialize(semester), indent=2))
    inserted = DB_Manager.add_semester_if_missing(semester)
    name = f"{semester.season.title()} {semester.year}"
    print(f"Inserted {name}" if inserted else f"{name} already exists; left unchanged")
    return semester


def main():
    run()


if __name__ == "__main__":
    main()

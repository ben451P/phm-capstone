from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from core.config import Config
from pipelines import run_calendar, run_semester


def main():
    now = datetime.now(timezone.utc)
    semester = run_semester.run(now.astimezone(ZoneInfo(Config.CAMPUS_TIMEZONE)).date())
    if semester is None:
        print("Skipping calendar ingestion: no active semester")
        return
    run_calendar.run(semester, now=now)


if __name__ == "__main__":
    main()

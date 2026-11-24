import argparse
from datetime import date
import json

from core.db import DB_Manager
from integrations.semester import get_current_semester


def main():
    parser = argparse.ArgumentParser(description="Discover the current UIUC semester and insert it if missing")
    parser.add_argument("--date", type=date.fromisoformat, help="Override today's date (YYYY-MM-DD)")
    parser.add_argument("--dry-run", action="store_true", help="Print the semester without accessing the database")
    args = parser.parse_args()

    semester = get_current_semester(args.date)
    if semester is None:
        print("No active semester found for this date; nothing written")
        return
    print(json.dumps(DB_Manager._serialize(semester), indent=2))
    if not args.dry_run:
        inserted = DB_Manager.add_semester_if_missing(semester)
        name = f"{semester.season.title()} {semester.year}"
        print(f"Inserted {name}" if inserted else f"{name} already exists; left unchanged")


if __name__ == "__main__":
    main()

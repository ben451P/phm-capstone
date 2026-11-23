import argparse
from dataclasses import asdict
import json

from core.db import DB_Manager
from integrations.gmail import GmailManager
from parsers.email_parser import EmailParser
from parsers.calendar_parser import CalendarParser


def main():
    parser = argparse.ArgumentParser(description="Fetch member calendars from Gmail")
    parser.add_argument("--semester", default="Fall 2026")
    parser.add_argument("--table", help="Destination enrollment table")
    parser.add_argument("--member-email-column", help="Enrollment column storing the member's email")
    args = parser.parse_args()
    if args.table and not args.member_email_column:
        parser.error("--table requires --member-email-column to map the enrollment's member")
    if args.member_email_column in {"location", "subject", "course_num", "section"}:
        parser.error("The member email column must not replace an enrollment field")

    semester = DB_Manager.get_semester_date_range(args.semester)
    events = []
    for message in GmailManager.fetch_messages(semester):
        calendars = EmailParser.parse_email(message, GmailManager.get_attachment)
        for calendar in calendars:
            events.extend(CalendarParser.parse_calendar(calendar, semester))

    rows = []
    print(rows)
    for event in events:
        row = asdict(event)
        if args.member_email_column:
            row.pop("member")
            row[args.member_email_column] = event.member.email if event.member else None
        rows.append(row)

    if args.table:
        DB_Manager.upload_data(rows, args.table)
        print(f"Uploaded {len(rows)} enrollments")
    else:
        print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()

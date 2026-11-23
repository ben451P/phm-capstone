import argparse
from dataclasses import asdict
import json
import sys

from core.db import DB_Manager
from integrations.gmail import GmailManager
from parsers.email_parser import EmailParser
from parsers.calendar_parser import CalendarParser
from parsers.contact_parser import ContactParser


def main():
    parser = argparse.ArgumentParser(description="Fetch member calendars from Gmail")
    parser.add_argument("--semester", default="Fall 2026", help="Semester date window used to search Gmail")
    parser.add_argument("--table", help="Destination enrollment table")
    parser.add_argument("--member-email-column", help="Enrollment column storing the member's email")
    args = parser.parse_args()
    if args.table and not args.member_email_column:
        parser.error("--table requires --member-email-column to map the enrollment's member")
    if args.member_email_column in {"location", "subject", "course_num", "section"}:
        parser.error("The member email column must not replace an enrollment field")

    MEMBERS_TABLE = "member"  # Member database table for name lookup

    members = DB_Manager.get_members(MEMBERS_TABLE)
    search_semester = DB_Manager.get_semester_date_range(args.semester)
    semesters = {(search_semester.season, search_semester.year): search_semester}
    events = []
    for message in GmailManager.fetch_messages(search_semester):
        calendars = EmailParser.parse_email(message, GmailManager.get_attachment)
        if not calendars: continue
        try:
            info = EmailParser.parse_schedule_info(message, GmailManager.get_attachment)
            member = ContactParser.find_member(info, members)
        except ValueError as error:
            print(f"Skipping calendars from message {message.get('id', 'unknown')}: {error}", file=sys.stderr)
            continue
        key = (info.season, info.year)
        if key not in semesters:
            semesters[key] = DB_Manager.get_semester_date_range(f"{info.season} {info.year}")
        semester = semesters[key]
        for calendar in calendars:
            events.extend(CalendarParser.parse_calendar(calendar, semester, member))

    rows = []
    for event in events:
        row = asdict(event)
        if args.member_email_column:
            row.pop("member")
            row[args.member_email_column] = event.member.email if event.member else None
        rows.append(row)

    if args.table:
        stored = DB_Manager.upload_data(rows, args.table)
        print(f"Inserted or updated {len(stored)} enrollments")
    else:
        print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()

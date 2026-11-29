from dataclasses import asdict
from datetime import datetime
import json
import sys

from core.config import Config
from core.db import DB_Manager
from core.models import Enrollment, Semester
from integrations.course_explorer import CourseExplorer, CourseNotFoundError
from integrations.gmail import GmailManager
from parsers.email_parser import EmailParser
from parsers.calendar_parser import CalendarParser
from parsers.contact_parser import ContactParser


def run(semester: Semester, now: datetime | None = None):
    members = DB_Manager.get_members(Config.MEMBER_TABLE)
    member_calendars = {}
    for message in GmailManager.fetch_messages(now=now):
        calendars = EmailParser.parse_email(message, GmailManager.get_attachment)
        if not calendars: continue
        try:
            info = EmailParser.parse_schedule_info(message, GmailManager.get_attachment)
            member = ContactParser.find_member(info, members)
        except ValueError as error:
            print(f"Skipping calendars from message {message.get('id', 'unknown')}: {error}", file=sys.stderr)
            continue
        if (info.year, info.season.lower()) != (semester.year, semester.season.lower()):
            print(f"Skipping message {message.get('id', 'unknown')}: schedule is outside the current semester", file=sys.stderr)
            continue
        owner_key = member.unique_id
        # Each email is a complete schedule snapshot, not an incremental change.
        received_key = (int(message["internalDate"]), message["id"])
        previous = member_calendars.get(owner_key)
        if previous is None or received_key > previous[2]:
            member_calendars[owner_key] = (member, calendars, received_key)

    events = []
    sections = []
    explorer = CourseExplorer()
    for member, calendars, _ in member_calendars.values():
        for parsed in CalendarParser.parse_sections(calendars, semester):
            try:
                # Resolve only calendar-matched sections. Course Explorer supplies
                # instructor, type, and location before the section is uploaded.
                section = explorer.get_section(parsed.course.subject, parsed.course.course_num, parsed.section_name, semester)
            except CourseNotFoundError as error:
                print(f"Skipping {parsed.course.subject} {parsed.course.course_num} {parsed.section_name} "
                      f"for member {member.unique_id} ({semester.season} {semester.year}): {error}", file=sys.stderr)
                continue
            if section not in sections:
                sections.append(section)
            enrollment = Enrollment(member, section)
            if enrollment not in events:
                events.append(enrollment)

    courses = []
    for event in events:
        if event.section.course not in courses:
            courses.append(event.section.course)
    print(json.dumps(DB_Manager._serialize([asdict(event) for event in events]), indent=2))
    if not events:
        print("No matching enrollments in the recent Gmail window; nothing written")
        return []
    semester_id = DB_Manager.get_semester_id(semester)
    course_ids = DB_Manager.upload_courses(courses, semester_id, Config.COURSE_TABLE)
    section_ids = DB_Manager.upload_sections(sections, course_ids, Config.SECTION_TABLE)
    stored_enrollments = DB_Manager.upload_enrollments(events, section_ids, Config.ENROLLMENT_TABLE)
    print(f"Resolved {len(course_ids)} courses")
    print(f"Resolved {len(section_ids)} sections with Course Explorer instructor information")
    print(f"Inserted or refreshed {len(stored_enrollments)} enrollments")
    return stored_enrollments


def main():
    from pipelines.run_daily import main as run_daily
    run_daily()


if __name__ == "__main__":
    main()

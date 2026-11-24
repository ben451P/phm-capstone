import argparse
from dataclasses import asdict
import json
import sys

from core.db import DB_Manager
from core.models import Enrollment
from integrations.course_explorer import CourseExplorer, CourseNotFoundError
from integrations.gmail import GmailManager
from parsers.email_parser import EmailParser
from parsers.calendar_parser import CalendarParser
from parsers.contact_parser import ContactParser


def main():
    parser = argparse.ArgumentParser(description="Fetch member calendars from Gmail")
    parser.add_argument("--semester", default="Fall 2026", help="Semester date window used to search Gmail")
    parser.add_argument("--table", help="Destination enrollment table; enables course and enrollment writes")
    parser.add_argument("--sections-table", default="section", help="Destination section table")
    parser.add_argument("--semester-id", help="Actual database semester ID for writes")
    parser.add_argument("--courses-table", default="course", help="Destination course table")
    args = parser.parse_args()
    MEMBERS_TABLE = "member"  # Member database table for name lookup

    members = DB_Manager.get_members(MEMBERS_TABLE)
    search_semester = DB_Manager.get_semester_date_range(args.semester)
    semesters = {(search_semester.season, search_semester.year): search_semester}
    member_calendars = {}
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
        owner_key = (member.email.strip().casefold(), semester.season, semester.year)
        if owner_key not in member_calendars:
            member_calendars[owner_key] = (member, semester, [])
        member_calendars[owner_key][2].extend(calendars)

    events = []
    sections = []
    explorer = CourseExplorer()
    for member, semester, calendars in member_calendars.values():
        if args.table and args.semester_id and (semester.year, semester.season) != (search_semester.year, search_semester.season):
            raise ValueError("Run each semester separately when writing with --semester-id")
        for parsed in CalendarParser.parse_sections(calendars, semester):
            try:
                section = explorer.get_section(parsed.course.subject, parsed.course.course_num, parsed.section_name, semester)
            except CourseNotFoundError as error:
                print(f"Skipping {parsed.course.subject} {parsed.course.course_num} {parsed.section_name} "
                      f"for {member.email} ({semester.season} {semester.year}): {error}", file=sys.stderr)
                continue
            if section not in sections:
                sections.append(section)
            enrollment = Enrollment(member, section)
            if enrollment not in events:
                events.append(enrollment)

    course_groups = {}
    for event in events:
        course = event.section.course
        key = (course.semester.year, course.semester.season.lower())
        if key not in course_groups:
            course_groups[key] = []
        if course not in course_groups[key]:
            course_groups[key].append(course)
    rows = [asdict(event) for event in events]
    print(json.dumps(DB_Manager._serialize(rows), indent=2))

    if args.table:
        semester_ids = {key: args.semester_id or DB_Manager.get_semester_id(courses[0].semester)
                        for key, courses in course_groups.items()}
        course_ids = {}
        for key, courses in course_groups.items():
            course_ids.update(DB_Manager.upload_courses(courses, semester_ids[key], args.courses_table))
        section_ids = DB_Manager.upload_sections(sections, course_ids, args.sections_table)
        stored_enrollments = DB_Manager.upload_enrollments(events, section_ids, args.table)
        print(f"Resolved {len(course_ids)} courses")
        print(f"Resolved {len(section_ids)} sections")
        print(f"Inserted {len(stored_enrollments)} enrollments")


if __name__ == "__main__":
    main()

import io
from collections import Counter
from icalendar import Calendar
import recurring_ical_events

from core.config import Config
from core.models import Semester, Enrollment, Member, Course, Section

class CalendarParser:
    @staticmethod
    def _parse_sections(events, semester: Semester) -> list[Section]:
        sections = {}
        for summary, location, occurrence in events:
            parts = summary.strip().split()
            if len(parts) < 3: continue
            course_name = " ".join(parts[:-3])
            subject, course_num, section = parts[-3:]
            if not subject or not course_num.isnumeric(): continue
            key = (subject.upper(), int(course_num), section)
            if key not in sections:
                sections[key] = {}
            sections[key][occurrence] = (course_name, location)

        to_return = []
        for (subject, course_num, section), occurrences in sections.items():
            course_name, location = Counter(occurrences.values()).most_common(1)[0][0]
            course = Course(subject, course_num, course_name, semester)
            to_return.append(Section(section, location, course))
        return to_return

    @staticmethod
    def _enrollments(sections: list[Section], member: Member) -> list[Enrollment]:
        enrollments = []
        for section in sections:
            enrollment = Enrollment(member, section)
            if enrollment not in enrollments:
                enrollments.append(enrollment)
        return enrollments

    @staticmethod
    def parse_sections(files: list[io.BytesIO], semester: Semester) -> list[Section]:
        """Group all of a member's calendars for this semester before assigning sections."""
        events = []
        for file in files:
            gcal = Calendar.from_ical(file.read())
            components = recurring_ical_events.of(gcal).between(semester.start_date, semester.end_date)
            for component in components:
                start = component.get("DTSTART")
                end = component.get("DTEND")
                events.append((
                    str(component.get("SUMMARY", "")),
                    str(component.get("LOCATION") or Config.UNKNOWN_LOCATION),
                    (str(start.dt) if start else "", str(end.dt) if end else "")
                ))
        return CalendarParser._parse_sections(events, semester)

    @staticmethod
    def parse_calendars(files: list[io.BytesIO], semester: Semester, member: Member) -> list[Enrollment]:
        return CalendarParser._enrollments(CalendarParser.parse_sections(files, semester), member)

    @staticmethod
    def parse_calendar(file: io.BytesIO, semester: Semester, member: Member) -> list[Enrollment]:
        return CalendarParser.parse_calendars([file], semester, member)

    @staticmethod
    def parse_events(events: list[dict], semester: Semester, member: Member) -> list[Enrollment]:
        """Parse events fetched directly from Google Calendar."""
        sections = CalendarParser._parse_sections(
            ((event.get("summary", ""), event.get("location") or Config.UNKNOWN_LOCATION,
              (event.get("start", {}).get("dateTime") or event.get("start", {}).get("date") or event.get("id", str(index)),
               event.get("end", {}).get("dateTime") or event.get("end", {}).get("date", "")))
             for index, event in enumerate(events) if event.get("status") != "cancelled"),
            semester
        )
        return CalendarParser._enrollments(sections, member)

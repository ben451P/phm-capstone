import io
from icalendar import Calendar
import recurring_ical_events

from core.models import Semester, Enrollment, Member

class CalendarParser:
    @staticmethod
    def _parse_events(events, member: Member | None) -> list[Enrollment]:
        to_return = []
        for summary, location in events:
            subject, course_num, section = summary.strip().split()[-3:]
            if not subject or not course_num: continue
            to_return.append(Enrollment(
                member=member,
                location=location,
                subject=subject,
                course_num=int(course_num),
                section=section
            ))
        return to_return

    @staticmethod
    def parse_calendar(file: io.BytesIO, semester: Semester, member: Member | None = None) -> list[Enrollment]:
        gcal = Calendar.from_ical(file.read())
        events = recurring_ical_events.of(gcal).between(semester.start_date, semester.end_date)
        return CalendarParser._parse_events(
            ((str(component.get("SUMMARY", "")),
              str(component.get("LOCATION") or "No location specified")) for component in events),
            member
        )

    @staticmethod
    def parse_events(events: list[dict], member: Member | None) -> list[Enrollment]:
        """Parse events fetched directly from Google Calendar."""
        return CalendarParser._parse_events(
            ((event.get("summary", ""), event.get("location") or "No location specified")
             for event in events if event.get("status") != "cancelled"),
            member
        )

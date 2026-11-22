import io
from icalendar import Calendar
import recurring_ical_events
from datetime import datetime

from data_structures import Semester, Enrollment, Member
from gmail_parser import GmailParser

class CalendarParser:
    def _parse_summary(summary: str) -> list[str]:
        summary_list = summary.strip().split()
        
        to_return = []

        counter = 0
        append_to_answer = False
        while counter < len(summary_list) - 1:
            if summary_list[counter].isupper() and summary_list[counter+1].isnumeric():
                append_to_answer = True
            if append_to_answer: to_return.append(summary_list[counter])
            counter += 1
        to_return.extend([""] * (3 - len(to_return)))
        return to_return

    def parse_calendar(file: io.BytesIO, semester: Semester, member: Member) -> datetime:
        start = semester.start_date
        end = semester.end_date
        gcal = Calendar.from_ical(file.read())

        events = recurring_ical_events.of(gcal).between(start, end)

        to_return = []

        for component in events:
            summary = component.get('SUMMARY')
            dtstart = component.get('DTSTART')
            start = dtstart.dt if dtstart else "N/A"

            dtend = component.get('DTEND')
            end = dtend.dt if dtend else "N/A"

            location = component.get('LOCATION') or 'No location specified'

            subject, course_num, section = CalendarParser._parse_summary(summary)

            if not subject or not course_num: continue

            to_return.append(
                Enrollment(
                    member=member,
                    location=location,
                    subject=subject,
                    course_num=course_num,
                    section=section
                )
            )

        return to_return
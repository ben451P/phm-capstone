from db_manager import DB_Manager
from gmail_parser import GmailParser
from calendar_parser import CalendarParser

from data_structures import Semester

semester_string = "Fall 2026"

semester: Semester = DB_Manager.get_semester_date_range(semester_string)

calendars = GmailParser.scrape_gmail_data(semester)

events = []
for calendar in calendars:
    CalendarParser.parse_calendar(calendar, semester)

"Discrete Structures CS 173 AL2"

'''return dict[Member: list[Course]], Semester'''
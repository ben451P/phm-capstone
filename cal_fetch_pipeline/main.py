from db_manager import DB_Manager
from gmail_parser import GmailParser
from calendar_parser import CalendarParser

semester_string = "Fall 2026"

start, end = DB_Manager.get_semester_date_range(semester_string)

blobs = GmailParser.scrape_gmail_data(start, end)

events = []
for blob in blobs:
    CalendarParser.parse_calendar(blob, start, end)

"Discrete Structures CS 173 AL2"
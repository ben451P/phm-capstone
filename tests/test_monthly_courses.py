import unittest
from contextlib import ExitStack
from datetime import date, datetime
from unittest.mock import patch
from xml.etree import ElementTree as ET

import requests

from core.models import Semester
from integrations.course_explorer import CourseExplorer
from pipelines import run_monthly_courses as monthly


def http_error(status):
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(response=response)


class MonthlyCoursesTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.current = self.stack.enter_context(patch.object(monthly, 'get_current_semester'))
        self.current.return_value = Semester(2026, 'fall', datetime(2026, 8, 24), datetime(2026, 12, 9))
        self.fetch = self.stack.enter_context(patch.object(monthly, 'fetch_xml'))
        self.sessions = self.stack.enter_context(patch.object(monthly, 'get_semester_sessions'))
        self.sessions.side_effect = lambda year, season: [{'session': '1', 'start_date': f'{year}-01-01', 'end_date': f'{year}-01-15'}]
        self.insert = self.stack.enter_context(patch.object(monthly.DB_Manager, 'add_semester_if_missing'))
        self.catalog = self.stack.enter_context(patch.object(monthly.run_courses, 'run', return_value={}))

    def test_fall_rolls_into_winter_then_spring(self):
        result = monthly.run(date(2026, 11, 28))
        self.assertEqual(list(result), ['Fall 2026', 'Winter 2027', 'Spring 2027'])
        self.assertEqual([(c.args[0].year, c.args[0].season) for c in self.insert.call_args_list],
                         [(2026, 'fall'), (2027, 'winter'), (2027, 'spring')])
        self.assertEqual(self.catalog.call_count, 3)

    def test_every_season_transition(self):
        for season, expected in [('winter', (2026, 'spring')), ('spring', (2026, 'summer')),
                                 ('summer', (2026, 'fall')), ('fall', (2027, 'winter'))]:
            self.assertEqual(monthly.next_term(2026, season), expected)

    def test_december_winter_uses_api_year(self):
        self.current.return_value = Semester(2027, 'winter', datetime(2026, 12, 18), datetime(2027, 1, 15))
        self.assertEqual(list(monthly.run(date(2026, 12, 20))), ['Winter 2027', 'Spring 2027', 'Summer 2027'])

    def test_gap_starts_at_upcoming_term(self):
        self.current.return_value = None
        for day, first in [(date(2026, 12, 12), 'Winter 2027'), (date(2027, 1, 17), 'Spring 2027'),
                           (date(2027, 5, 10), 'Summer 2027'), (date(2027, 8, 20), 'Fall 2027')]:
            self.assertEqual(next(iter(monthly.run(day))), first)

    def test_unpublished_future_does_not_replace_with_fourth_term(self):
        self.fetch.side_effect = [None, http_error(404), None]
        self.assertEqual(list(monthly.run(date(2026, 11, 28))), ['Fall 2026', 'Spring 2027'])
        self.assertEqual(self.insert.call_count, 2)
        self.assertEqual(self.fetch.call_count, 3)

    def test_missing_current_catalog_fails(self):
        self.fetch.side_effect = http_error(404)
        with self.assertRaises(requests.HTTPError):
            monthly.run(date(2026, 11, 28))
        self.insert.assert_not_called()

    def test_server_errors_are_not_treated_as_unpublished(self):
        self.fetch.side_effect = http_error(503)
        with self.assertRaises(requests.HTTPError):
            monthly.run(date(2026, 11, 28))
        self.insert.assert_not_called()

    def test_subject_404_is_not_silently_skipped(self):
        self.catalog.side_effect = http_error(404)
        with self.assertRaises(requests.HTTPError):
            monthly.run(date(2026, 11, 28))

    def test_invalid_dates_fail_before_future_term_write(self):
        self.sessions.side_effect = ValueError('Invalid dates')
        with self.assertRaises(ValueError):
            monthly.run(date(2026, 11, 28))
        self.assertEqual(self.insert.call_count, 1)

    def test_term_saved_before_courses(self):
        events = []
        self.insert.side_effect = lambda term: events.append(('semester', term.season))
        self.catalog.side_effect = lambda term: events.append(('courses', term.season))
        monthly.run(date(2026, 11, 28))
        self.assertEqual(events, [('semester', 'fall'), ('courses', 'fall'),
                                  ('semester', 'winter'), ('courses', 'winter'),
                                  ('semester', 'spring'), ('courses', 'spring')])

    def test_catalog_api_reads_all_subjects(self):
        term = self.current.return_value
        responses = [ET.fromstring('<term><subjects><subject id="CS"/><subject id="MATH"/></subjects></term>'),
                     ET.fromstring('<subject><courses><course id="173">Discrete Structures</course></courses></subject>'),
                     ET.fromstring('<subject><courses><course id="241">Calculus III</course></courses></subject>')]
        with patch('integrations.course_explorer.fetch_xml', side_effect=responses) as fetch:
            courses = CourseExplorer.get_semester_courses(term)
        self.assertEqual([(c.subject, c.course_num) for c in courses], [('CS', 173), ('MATH', 241)])
        self.assertEqual(fetch.call_count, 3)


if __name__ == '__main__':
    unittest.main()

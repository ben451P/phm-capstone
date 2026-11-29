import unittest
from unittest.mock import patch
from contextlib import ExitStack
from datetime import datetime
from xml.etree import ElementTree as ET
from core.models import Semester, Course, Section, Member, ScheduleInfo
from core.db import DB_Manager
from integrations.course_explorer import CourseExplorer, instructor_names
from pipelines import run_courses, run_calendar

class InstructorTests(unittest.TestCase):
    def test_names_deduplicate_and_preserve_team(self):
        detail = ET.fromstring('''<section><meetings><meeting><instructors>
          <instructor firstName="C" lastName="Evans">Evans, C</instructor>
          <instructor firstName="A" lastName="Smith">Smith, A</instructor>
          <instructor firstName="C" lastName="Evans">Evans, C</instructor>
          </instructors></meeting></meetings></section>''')
        self.assertEqual(instructor_names(detail), 'A Smith; C Evans')
        self.assertIsNone(instructor_names(ET.fromstring('<section/>')))
        self.assertIsNone(instructor_names(ET.fromstring('<section><instructors><instructor>Staff</instructor></instructors></section>')))

    def test_section_fetch_and_upload_include_instructor(self):
        term = Semester(2026, 'fall', datetime(2026,8,20), datetime(2026,12,20))
        explorer = CourseExplorer()
        course_xml = ET.fromstring('<course><label>Discrete Structures</label><sections><section id="51495">AL1</section></sections></course>')
        section_xml = ET.fromstring('<section><sectionNumber>AL1</sectionNumber><meetings><meeting><type>Lecture</type><instructors><instructor firstName="C" lastName="Evans"/></instructors></meeting></meetings></section>')
        with patch.object(explorer, '_fetch_xml', side_effect=[course_xml, section_xml]):
            section = explorer.get_section('CS', 173, 'AL1', term)
        self.assertEqual(section.instructor, 'C Evans')
        with patch.object(DB_Manager, '_sync_generated_rows', return_value={(9, 'AL1'): 7}) as sync:
            DB_Manager.upload_sections([section], {DB_Manager.course_key(section.course): 9})
        self.assertEqual(sync.call_args.args[0][0]['instructor'], 'C Evans')

    def test_catalog_run_does_not_fetch_or_upload_sections(self):
        term = Semester(2026, 'fall', datetime(2026,8,20), datetime(2026,12,20))
        course = Course('CS',173,'Discrete Structures',term)
        ids = {DB_Manager.course_key(course): 9}
        with patch.object(CourseExplorer,'get_semester_courses',return_value=[course]), patch.object(CourseExplorer,'get_course_sections') as fetch, patch.object(CourseExplorer,'get_section') as fetch_one, patch.object(DB_Manager,'get_semester_id',return_value='Fall 2026'), patch.object(DB_Manager,'upload_courses',return_value=ids), patch.object(DB_Manager,'upload_sections') as upload:
            self.assertEqual(run_courses.run(term),ids)
            fetch.assert_not_called()
            fetch_one.assert_not_called()
            upload.assert_not_called()

    def test_calendar_fetches_instructor_for_matched_section_before_upload(self):
        term = Semester(2026, 'fall', datetime(2026,8,20), datetime(2026,12,20))
        course = Course('CS',173,'Discrete Structures',term)
        parsed = Section('AL1','Calendar room',course)
        member = Member('Test','Member','test@example.com','senior','',unique_id=42)
        info = ScheduleInfo('Test','Member','fall',2026)
        course_xml = ET.fromstring('<course><label>Discrete Structures</label><sections><section id="51495">AL1</section></sections></course>')
        section_xml = ET.fromstring('<section><sectionNumber>AL1</sectionNumber><meetings><meeting><type>Lecture</type><instructors><instructor firstName="C" lastName="Evans"/></instructors></meeting></meetings></section>')
        course_ids = {DB_Manager.course_key(course): 9}
        section_ids = {DB_Manager.section_key(parsed): 7}
        with ExitStack() as stack:
            stack.enter_context(patch.object(DB_Manager,'get_members',return_value=[member]))
            stack.enter_context(patch.object(run_calendar.GmailManager,'fetch_messages',return_value=[{'id':'msg-1','internalDate':'123'}]))
            stack.enter_context(patch.object(run_calendar.EmailParser,'parse_email',return_value=['calendar']))
            stack.enter_context(patch.object(run_calendar.EmailParser,'parse_schedule_info',return_value=info))
            stack.enter_context(patch.object(run_calendar.ContactParser,'find_member',return_value=member))
            stack.enter_context(patch.object(run_calendar.CalendarParser,'parse_sections',return_value=[parsed]))
            fetch = stack.enter_context(patch.object(CourseExplorer,'_fetch_xml',side_effect=[course_xml,section_xml]))
            fetch_all = stack.enter_context(patch.object(CourseExplorer,'get_course_sections'))
            stack.enter_context(patch.object(DB_Manager,'get_semester_id',return_value='Fall 2026'))
            upload_courses = stack.enter_context(patch.object(DB_Manager,'upload_courses',return_value=course_ids))
            upload_sections = stack.enter_context(patch.object(DB_Manager,'upload_sections',return_value=section_ids))
            upload_enrollments = stack.enter_context(patch.object(DB_Manager,'upload_enrollments',return_value=[{'member_id':42,'section_id':7}]))
            result = run_calendar.run(term)
        self.assertEqual(result,[{'member_id':42,'section_id':7}])
        self.assertEqual(fetch.call_count,2)
        self.assertTrue(fetch.call_args.args[0].endswith('/173/51495.xml'))
        fetch_all.assert_not_called()
        self.assertEqual(upload_courses.call_args.args[0],[course])
        uploaded_section = upload_sections.call_args.args[0][0]
        self.assertEqual(uploaded_section.instructor,'C Evans')
        self.assertEqual(uploaded_section.section_name,'AL1')
        self.assertEqual(upload_sections.call_args.args[1],course_ids)
        self.assertEqual(upload_enrollments.call_args.args[0][0].section,uploaded_section)
        self.assertEqual(upload_enrollments.call_args.args[1],section_ids)

if __name__ == '__main__':
    unittest.main()

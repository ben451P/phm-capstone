from dataclasses import dataclass
from datetime import datetime

from core.config import Config

@dataclass
class Member:
    first_name: str
    last_name: str
    email: str
    grade_level: str
    phone_number: str
    unique_id: int | None = None

@dataclass
class Semester:
    year: int
    season: str
    start_date: datetime
    end_date: datetime

@dataclass
class Course:
    # course_code is <subject> <course_num>; the database generates course_id.
    subject: str
    course_num: int
    course_name: str
    semester: Semester

@dataclass
class Section:
    section_name: str
    location: str
    course: Course
    type: str = Config.UNKNOWN_SECTION_TYPE
    instructor: str | None = None

@dataclass
class Enrollment:
    member: Member
    section: Section

@dataclass
class ScheduleInfo:
    first_name: str
    last_name: str
    season: str
    year: int
    classification: str = ""
    copied_emails: tuple[str, ...] = ()

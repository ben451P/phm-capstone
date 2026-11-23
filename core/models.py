from dataclasses import dataclass
from datetime import datetime

@dataclass
class Member:
    first_name: str
    last_name: str
    email: str
    grade_level: str
    phone_number: str

@dataclass
class Semester:
    year: int
    season: str
    start_date: datetime
    end_date: datetime

@dataclass
class Course:
    course_id: str
    course_name: str
    semester: Semester

@dataclass
class Enrollment:
    member: Member | None
    location: str
    subject: str
    course_num: int
    section: str


@dataclass
class ScheduleInfo:
    first_name: str
    last_name: str
    season: str
    year: int
    classification: str = ""
    copied_emails: tuple[str, ...] = ()

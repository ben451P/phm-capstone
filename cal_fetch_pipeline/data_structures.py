from dataclasses import dataclass
from datetime import datetime

@dataclass
class Member:
    pass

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
    member: Member
    location: str
    subject: str
    course_num: int
    section: str
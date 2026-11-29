from core.config import Config
from core.db import DB_Manager
from core.models import Semester
from integrations.course_explorer import CourseExplorer
from pipelines import run_semester


def run(semester: Semester):
    courses = CourseExplorer.get_semester_courses(semester)
    print(f"Fetched {len(courses)} courses for {semester.season.title()} {semester.year}")
    semester_id = DB_Manager.get_semester_id(semester)
    course_ids = DB_Manager.upload_courses(courses, semester_id, Config.COURSE_TABLE)
    print(f"Resolved {len(course_ids)} catalog courses")
    return course_ids


def main():
    semester = run_semester.run()
    if semester is not None:
        run(semester)


if __name__ == "__main__":
    main()

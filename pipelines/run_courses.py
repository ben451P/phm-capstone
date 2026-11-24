import argparse
import json

from core.db import DB_Manager
from integrations.course_explorer import CourseExplorer


def main():
    parser = argparse.ArgumentParser(description="Fetch the complete semester course catalog")
    parser.add_argument("--semester", required=True, help="For example: Fall 2026")
    parser.add_argument("--semester-id", help="Actual semester key stored in course.semester_id")
    parser.add_argument("--table", help="Write the catalog to this course table after printing")
    args = parser.parse_args()
    semester = DB_Manager.get_semester_date_range(args.semester)
    courses = CourseExplorer.get_semester_courses(semester)
    print(json.dumps(DB_Manager._serialize(courses), indent=2))
    if args.table:
        semester_id = args.semester_id or DB_Manager.get_semester_id(semester)
        course_ids = DB_Manager.upload_courses(courses, semester_id, args.table)
        print(f"Resolved {len(course_ids)} catalog courses")


if __name__ == "__main__":
    main()

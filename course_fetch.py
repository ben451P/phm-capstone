"""Compatibility entry point for Course Explorer fetches."""
from integrations.course_explorer import BASE_URL, CourseExplorer, fetch_xml, get_text


def get_course_sections(subject, course_num, semester):
    return CourseExplorer().get_course_sections(subject, course_num, semester)


def get_semester_courses(semester):
    return CourseExplorer.get_semester_courses(semester)


if __name__ == "__main__":
    from pipelines.run_courses import main
    main()

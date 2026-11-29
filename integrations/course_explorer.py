from urllib.parse import urljoin
import requests
import xml.etree.ElementTree as ET

from core.config import Config
from core.models import Semester, Course, Section

BASE_URL = Config.COURSE_EXPLORER_URL


def fetch_xml(url: str) -> ET.Element:
    response = requests.get(url, timeout=Config.COURSE_HTTP_TIMEOUT)
    response.raise_for_status()
    root = ET.fromstring(response.content)
    for element in root.iter():
        element.tag = element.tag.split("}")[-1]
    return root


def get_text(element, *paths) -> str:
    for path in paths:
        value = element.findtext(path)
        if value and value.strip():
            return value.strip()
    return ""


def instructor_names(detail: ET.Element) -> str | None:
    """Keep co-teaching teams together; deduplicate repeated meeting instructors."""
    names = set()
    for instructor in detail.findall(".//instructors/instructor"):
        first = instructor.get("firstName", "").strip()
        last = instructor.get("lastName", "").strip()
        name = " ".join(part for part in (first, last) if part)
        if not name:
            name = " ".join("".join(instructor.itertext()).split())
        if name and name.casefold() not in {"tba", "staff", "arranged"}:
            names.add(name)
    return "; ".join(sorted(names, key=str.casefold)) or None


def normalize_type(value: str) -> str:
    value = value.strip().lower()
    if value in {"lec", "lecture"}:
        return "lecture"
    if value in {"dis", "rec", "discussion", "recitation"}:
        return "discussion"
    if value in {"lab", "laboratory"}:
        return "laboratory"
    return value or Config.UNKNOWN_SECTION_TYPE


class CourseNotFoundError(ValueError):
    """The requested course or section is unavailable in Course Explorer."""
    pass


class CourseExplorer:
    def __init__(self):
        # A fresh client per pipeline run avoids stale cross-run results.
        self.course_cache = {}
        self.section_cache = {}
        self.missing_urls = set()

    def _fetch_xml(self, url):
        if url in self.missing_urls:
            raise CourseNotFoundError(f"Course Explorer returned 404 for {url}")
        try:
            return fetch_xml(url)
        except requests.HTTPError as error:
            if error.response is None or error.response.status_code != 404:
                raise
            self.missing_urls.add(url)
            raise CourseNotFoundError(f"Course Explorer returned 404 for {url}") from error

    @staticmethod
    def get_semester_courses(semester: Semester) -> list[Course]:
        url = f"{BASE_URL}/{semester.year}/{semester.season.lower()}.xml"
        term = fetch_xml(url)
        subjects = term.find("subjects")
        if subjects is None:
            raise ValueError("Course Explorer returned no subject listing")
        courses = []
        for subject_ref in subjects.findall("subject"):
            subject = subject_ref.attrib["id"]
            subject_url = urljoin(url, subject_ref.get("href") or f"{semester.season.lower()}/{subject}.xml")
            root = fetch_xml(subject_url)
            listing = root.find("courses")
            if listing is None:
                raise ValueError(f"Course Explorer returned no course listing for {subject}")
            for course_ref in listing.findall("course"):
                courses.append(Course(
                    subject=subject,
                    course_num=int(course_ref.attrib["id"]),
                    course_name=(course_ref.text or "").strip(),
                    semester=semester
                ))
        return courses

    def get_course(self, subject: str, course_num: int, semester: Semester) -> Course:
        key = (semester.year, semester.season.lower(), subject.upper(), course_num)
        if key not in self.course_cache:
            url = f"{BASE_URL}/{key[0]}/{key[1]}/{key[2]}/{key[3]}.xml"
            root = self._fetch_xml(url)
            name = get_text(root, "label", "title")
            if not name:
                raise ValueError(f"Missing course title for {subject} {course_num}")
            course = Course(subject.upper(), course_num, name, semester)
            self.course_cache[key] = (course, root, url)
        return self.course_cache[key][0]

    def get_section(self, subject: str, course_num: int, section_name: str, semester: Semester) -> Section:
        key = (semester.year, semester.season.lower(), subject.upper(), course_num)
        course = self.get_course(subject, course_num, semester)
        cache_key = (*key, section_name)
        if cache_key not in self.section_cache:
            _, root, url = self.course_cache[key]
            matches = [ref for ref in root.findall("sections/section")
                       if (ref.text or "").strip() == section_name]
            if not matches:
                raise CourseNotFoundError(f"Section {section_name} is not listed for {subject} {course_num} in {semester.season} {semester.year}")
            if len(matches) != 1:
                raise ValueError(f"Expected one section {section_name} for {subject} {course_num}")
            ref = matches[0]
            href = ref.get("href") or f"{course_num}/{ref.attrib['id']}.xml"
            detail = self._fetch_xml(urljoin(url, href))
            actual_name = get_text(detail, "sectionNumber")
            if actual_name != section_name:
                raise ValueError(f"Section mismatch: expected {section_name}, received {actual_name}")
            locations = []
            types = []
            for meeting in detail.findall(".//meeting"):
                raw_type = get_text(meeting, "type", "meetingType")
                if not raw_type:
                    type_element = meeting.find("type")
                    raw_type = type_element.get("code", "") if type_element is not None else ""
                if raw_type:
                    meeting_type = normalize_type(raw_type)
                    if meeting_type not in types:
                        types.append(meeting_type)
                location = " ".join(value for value in (
                    get_text(meeting, "roomNumber"), get_text(meeting, "buildingName")
                ) if value)
                if location and location not in locations:
                    locations.append(location)
            self.section_cache[cache_key] = Section(
                section_name=section_name,
                location="; ".join(locations) or Config.API_UNKNOWN_LOCATION,
                course=course,
                instructor=instructor_names(detail),
                type=" / ".join(sorted(types)) if types else normalize_type(get_text(detail, "type"))
            )
        return self.section_cache[cache_key]

    def get_course_sections(self, subject: str, course_num: int, semester: Semester) -> list[Section]:
        self.get_course(subject, course_num, semester)
        key = (semester.year, semester.season.lower(), subject.upper(), course_num)
        _, root, _ = self.course_cache[key]
        return [self.get_section(subject, course_num, (ref.text or "").strip(), semester)
                for ref in root.findall("sections/section")]

import os
from dataclasses import asdict, is_dataclass
from datetime import date, datetime, timezone
from supabase import create_client, Client
from dotenv import load_dotenv

from core.config import Config
from core.models import Semester, Member
from core.matching_rules import DEFAULT_RULES, TABLE_RULES

load_dotenv(Config.ENV_PATH)

class DB_Manager:
    _client: Client = None
    _authenticated = False

    @staticmethod
    def _get_client() -> Client:
        if DB_Manager._client is None:
            url = os.getenv("SUPABASE_ENDPOINT")
            key = os.getenv("SUPABASE_PUBLIC_KEY")
            if not url or not key:
                raise ValueError("Set SUPABASE_ENDPOINT and SUPABASE_PUBLIC_KEY in .env")
            DB_Manager._client = create_client(url, key)
        return DB_Manager._client

    @staticmethod
    def _authenticate():
        client = DB_Manager._get_client()
        if not DB_Manager._authenticated:
            email = os.getenv("SUPABASE_EMAIL")
            password = os.getenv("SUPABASE_PASSWORD")
            if not email or not password:
                raise ValueError("Set SUPABASE_EMAIL and SUPABASE_PASSWORD for the authorized ingestion account")
            client.auth.sign_in_with_password({"email": email, "password": password})
            DB_Manager._authenticated = True
        return client

    # should receive a string in the form of "Fall 2026"
    @staticmethod
    def get_semester_date_range(full_string: str) -> Semester:
        season, year = full_string.strip().split()
        season = season.lower()
        year = int(year)

        response = (
            DB_Manager._get_client().table(Config.SEMESTER_TABLE)
            .select("start_date, end_date")
            .eq("year", year)
            .eq("season", season)
            .execute()
        )
        if not response.data:
            raise ValueError(f"Semester not found: {full_string}")

        return Semester(
            year=year,
            season=season,
            start_date=datetime.fromisoformat(response.data[0]["start_date"]),
            end_date=datetime.fromisoformat(response.data[0]["end_date"])
        )

    @staticmethod
    def read_data(table, primary_key=None, client=None):
        """Read every page in primary-key order."""
        if client is None:
            client = DB_Manager._get_client()
        if primary_key is None:
            primary_key = {Config.COURSE_TABLE: "course_id", Config.SECTION_TABLE: "section_id",
                           Config.ENROLLMENT_TABLE: ("member_id", "section_id")}.get(table, "unique_id")
        rows = []
        while True:
            query = client.table(table).select("*")
            keys = (primary_key,) if isinstance(primary_key, str) else primary_key
            for key in keys:
                query = query.order(key)
            response = query.range(len(rows), len(rows) + Config.DB_PAGE_SIZE - 1).execute()
            if not response.data:
                return rows
            rows.extend(response.data)

    @staticmethod
    def get_members(table=Config.MEMBER_TABLE) -> list[Member]:
        rows = DB_Manager.read_data(table, client=DB_Manager._authenticate())
        return [Member(
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            grade_level=row["grade_level"],
            phone_number=row["phone_number"],
            unique_id=row["unique_id"]
        ) for row in rows]

    @staticmethod
    def _serialize(payload):
        if is_dataclass(payload):
            payload = asdict(payload)
        if isinstance(payload, dict):
            return {key: DB_Manager._serialize(value) for key, value in payload.items()}
        if isinstance(payload, (list, tuple)):
            return [DB_Manager._serialize(value) for value in payload]
        if isinstance(payload, (date, datetime)):
            return payload.isoformat()
        return payload

    @staticmethod
    def upload_data(payload, table, rules=None):
        """Compare rows before writing; return only inserted or updated records."""
        payload = DB_Manager._serialize(payload)
        if payload == []:
            return []
        if not isinstance(payload, (dict, list)):
            raise TypeError("Payload must be a dataclass, dictionary, or list of rows")
        if isinstance(payload, list) and any(not isinstance(row, dict) for row in payload):
            raise TypeError("Each row must be a dataclass or dictionary")
        if not table or not table.strip():
            raise ValueError("A table name is required")

        if rules is None:
            rules = TABLE_RULES.get(table, DEFAULT_RULES)
        client = DB_Manager._authenticate()
        existing = DB_Manager.read_data(table, rules.primary_key, client)
        planned = [dict(row) for row in existing]
        rows = payload if isinstance(payload, list) else [payload]

        # Plan the whole batch first. Matching by field values rather than list
        # position preserves identities when the sheet is reordered.
        for row in rows:
            if row.get(rules.primary_key) is None:
                row.pop(rules.primary_key, None)
            if rules.primary_key in row:
                raise ValueError("Leave the primary key out of incoming rows; existing IDs are preserved")
            rules.matches(row, row)
            matches = [index for index, old in enumerate(planned) if rules.matches(old, row)]
            if len(matches) > 1:
                raise ValueError("Multiple rows match the incoming record; resolve the ambiguity before uploading")
            if matches:
                index = matches[0]
                planned[index].update(row)
            else:
                planned.append(dict(row))

        changes = []
        for index, row in enumerate(planned):
            if index < len(existing):
                old = existing[index]
                fields = {key: value for key, value in row.items()
                          if key != rules.primary_key and (key not in old or old[key] != value)}
                if fields:
                    if old.get(rules.primary_key) is None:
                        raise ValueError("An existing row has no primary key")
                    changes.append((old[rules.primary_key], fields))
            else:
                changes.append((None, row))

        stored = []
        for unique_id, fields in changes:
            if unique_id is None:
                # Let the database identity/sequence allocate the next ID.
                response = client.table(table).insert(fields).execute()
            else:
                response = (
                    client.table(table).update(fields)
                    .eq(rules.primary_key, unique_id).execute()
                )
            stored.extend(response.data or [])
        return stored

    @staticmethod
    def add_semester_if_missing(semester: Semester) -> bool:
        """Insert a missing term without changing any existing semester data."""
        season = semester.season.strip().lower()
        if season not in Config.SEASONS:
            raise ValueError(f"Invalid semester: {season}")
        if semester.end_date < semester.start_date:
            raise ValueError("Semester end date precedes its start date")
        client = DB_Manager._authenticate()
        existing = DB_Manager.read_data(Config.SEMESTER_TABLE, client=client)
        if any(row["year"] == semester.year and row["season"].strip().lower() == season for row in existing):
            return False
        unique_id = f"{season.title()} {semester.year}"
        if any(row["unique_id"] == unique_id for row in existing):
            raise ValueError(f"Semester ID {unique_id} already belongs to a different term")
        client.table(Config.SEMESTER_TABLE).insert({
            "unique_id": unique_id,
            "year": semester.year,
            "season": season,
            "start_date": semester.start_date.isoformat(),
            "end_date": semester.end_date.isoformat()
        }).execute()
        return True

    @staticmethod
    def course_key(course):
        return (course.semester.year, course.semester.season.lower(), course.subject.upper(), course.course_num)

    @staticmethod
    def get_semester_id(semester):
        response = (DB_Manager._authenticate().table(Config.SEMESTER_TABLE).select("unique_id")
                    .eq("year", semester.year).eq("season", semester.season.lower()).execute())
        if len(response.data or []) != 1 or response.data[0].get("unique_id") is None:
            raise ValueError("Semester must have one unique_id for the given year and season")
        return str(response.data[0]["unique_id"])

    @staticmethod
    def section_key(section):
        return (*DB_Manager.course_key(section.course), section.section_name)

    @staticmethod
    def _sync_generated_rows(rows, table, primary_key, match_columns):
        """Read before writing and map natural keys to existing or generated IDs."""
        planned = {}
        for row in rows:
            key = tuple(row[column] for column in match_columns)
            if key in planned and planned[key] != row:
                raise ValueError(f"Conflicting rows for {table}: {key}")
            planned[key] = row
        if not planned:
            return {}
        client = DB_Manager._authenticate()
        existing = DB_Manager.read_data(table, primary_key, client)
        indexed = {tuple(row[column] for column in match_columns): row for row in existing}
        result = {}
        new_rows = []
        updates = []
        for key, row in planned.items():
            old = indexed.get(key)
            if old is None:
                new_rows.append(row)
            else:
                result[key] = old[primary_key]
                fields = {column: value for column, value in row.items() if old.get(column) != value}
                if fields:
                    updates.append((old[primary_key], fields))
        for offset in range(0, len(new_rows), Config.DB_BATCH_SIZE):
            batch = new_rows[offset:offset + Config.DB_BATCH_SIZE]
            response = client.table(table).insert(batch).execute()
            returned = {tuple(row[column] for column in match_columns): row[primary_key]
                        for row in response.data or []}
            if any(tuple(row[column] for column in match_columns) not in returned for row in batch):
                raise ValueError(f"Insert into {table} did not return all generated IDs")
            result.update(returned)
        for row_id, fields in updates:
            client.table(table).update(fields).eq(primary_key, row_id).execute()
        return result

    @staticmethod
    def upload_courses(courses, semester_id, table=Config.COURSE_TABLE):
        """Match (course_code, semester_id); return generated IDs keyed by course."""
        if not courses:
            return {}
        if not semester_id or len(str(semester_id)) > Config.SEMESTER_ID_LENGTH:
            raise ValueError("Provide a semester_id of at most 20 characters")
        if len({(course.semester.year, course.semester.season.lower()) for course in courses}) != 1:
            raise ValueError("Upload one semester's catalog at a time")
        rows = []
        for course in courses:
            code = f"{course.subject.upper()} {course.course_num}"
            if len(code) > Config.COURSE_CODE_LENGTH or not course.course_name or len(course.course_name) > Config.COURSE_NAME_LENGTH:
                raise ValueError(f"Course code/title exceeds the schema limits: {code}")
            rows.append({"course_code": code, "course_name": course.course_name, "semester_id": str(semester_id)})
        ids = DB_Manager._sync_generated_rows(rows, table, "course_id", ("course_code", "semester_id"))
        return {DB_Manager.course_key(course): ids[(f"{course.subject.upper()} {course.course_num}", str(semester_id))]
                for course in courses}

    @staticmethod
    def upload_sections(sections, course_ids, table=Config.SECTION_TABLE):
        """Match (course_id, section_name); preserve IDs when type/location change."""
        rows = []
        for section in sections:
            if not section.section_name or len(section.section_name) > Config.SECTION_NAME_LENGTH:
                raise ValueError("Section names must contain 1–20 characters")
            if not section.type or len(section.type) > Config.SECTION_TYPE_LENGTH:
                raise ValueError("Section types must contain 1–50 characters")
            rows.append({
                "course_id": course_ids[DB_Manager.course_key(section.course)],
                "section_name": section.section_name,
                "type": section.type,
                "location": section.location,
                "instructor": section.instructor
            })
        ids = DB_Manager._sync_generated_rows(rows, table, "section_id", ("course_id", "section_name"))
        return {DB_Manager.section_key(section): ids[(course_ids[DB_Manager.course_key(section.course)], section.section_name)]
                for section in sections}

    @staticmethod
    def upload_enrollments(enrollments, section_ids, table=Config.ENROLLMENT_TABLE):
        """Refresh the submitted schedule with one timestamp, preserving omitted rows."""
        planned = {}
        for enrollment in enrollments:
            member_id = enrollment.member.unique_id
            if member_id is None:
                raise ValueError("Enrollment members must be loaded from the database with unique_id")
            section_id = section_ids[DB_Manager.section_key(enrollment.section)]
            planned[(member_id, section_id)] = {"member_id": member_id, "section_id": section_id}
        if not planned:
            return []
        client = DB_Manager._authenticate()
        existing = DB_Manager.read_data(table, ("member_id", "section_id"), client)
        keys = {(row["member_id"], row["section_id"]) for row in existing}
        timestamp = datetime.now(timezone.utc).isoformat()
        rows = [dict(row, last_updated=timestamp) for key, row in planned.items() if key not in keys]
        stored = []
        for offset in range(0, len(rows), Config.DB_BATCH_SIZE):
            response = client.table(table).insert(rows[offset:offset + Config.DB_BATCH_SIZE]).execute()
            stored.extend(response.data or [])
        for member_id, section_id in planned:
            if (member_id, section_id) not in keys:
                continue
            response = (client.table(table).update({"last_updated": timestamp})
                        .eq("member_id", member_id).eq("section_id", section_id).execute())
            stored.extend(response.data or [])
        return stored

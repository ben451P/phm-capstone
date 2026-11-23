import os
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from pathlib import Path
from supabase import create_client, Client
from dotenv import load_dotenv

from core.models import Semester, Member
from core.matching_rules import DEFAULT_RULES, TABLE_RULES

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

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
            if bool(email) != bool(password):
                raise ValueError("Set both SUPABASE_EMAIL and SUPABASE_PASSWORD")
            if email and password:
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
            DB_Manager._get_client().table("semester")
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
    def read_data(table, primary_key="unique_id", client=None):
        """Read every page in primary-key order."""
        if client is None:
            client = DB_Manager._get_client()
        rows = []
        while True:
            response = (
                client.table(table).select("*").order(primary_key)
                .range(len(rows), len(rows) + 499).execute()
            )
            if not response.data:
                return rows
            rows.extend(response.data)

    @staticmethod
    def get_members(table="members") -> list[Member]:
        rows = DB_Manager.read_data(table, client=DB_Manager._authenticate())
        return [Member(
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=row["email"],
            grade_level=row["grade_level"],
            phone_number=row["phone_number"]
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

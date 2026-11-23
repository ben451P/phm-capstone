import os
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from pathlib import Path
from supabase import create_client, Client
from dotenv import load_dotenv

from core.models import Semester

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
    def read_data(table):
        response = DB_Manager._get_client().table(table).select("*").execute()
        return response.data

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
    def upload_data(payload, table):
        """Insert rows and return the stored data. Table columns must match the payload."""
        payload = DB_Manager._serialize(payload)
        if payload == []:
            return []
        if not isinstance(payload, (dict, list)):
            raise TypeError("Payload must be a dataclass, dictionary, or list of rows")
        if isinstance(payload, list) and any(not isinstance(row, dict) for row in payload):
            raise TypeError("Each row must be a dataclass or dictionary")
        if not table or not table.strip():
            raise ValueError("A table name is required")

        response = DB_Manager._authenticate().table(table).insert(payload).execute()
        return response.data

import os
from supabase import create_client, Client
from dotenv import load_dotenv
from datetime import datetime

from data_structures import Semester

load_dotenv()

url: str = os.getenv("SUPABASE_ENDPOINT")
key: str = os.getenv("SUPABASE_PUBLIC_KEY")
supabase: Client = create_client(url, key)

class DB_Manager:
    # should recieve a string in the form of "Fall 2026"
    @staticmethod
    def get_semester_date_range(full_string: str) -> Semester:
        season, year = full_string.strip().split()

        season = season.lower()
        year = int(year)

        response = (
            supabase.table("semester")
            .select("start_date, end_date")
            .eq("year", year)
            .eq("season", season)
            .execute()
        )

        start_time = datetime.fromisoformat(response.data[0]["start_date"])
        end_time = datetime.fromisoformat(response.data[0]["end_date"])

        to_return = Semester(
            year=year,
            season=season,
            start_date=start_time,
            end_date=end_time
        )

        return to_return

    @staticmethod
    def upload_data(payload, table):
        pass
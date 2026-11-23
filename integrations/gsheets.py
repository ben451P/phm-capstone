import os
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

class GSheetsManager:
    @staticmethod
    def read_spreadsheet() -> list[list[str]]:
        """Fetch raw rows, including the header, from the contact sheet."""
        spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID", "1KoQE_J6OEkfvVAdfsO2Cy7JdIHNRvZykdYMCdMPKJ44")
        range_name = os.getenv("GOOGLE_SPREADSHEET_RANGE", "A:G")
        token_path = Path(__file__).resolve().parents[1] / "secrets/token.json"
        creds = Credentials.from_authorized_user_file(
            str(token_path), ["https://www.googleapis.com/auth/spreadsheets.readonly"]
        )
        service = build("sheets", "v4", credentials=creds)
        result = (
            service.spreadsheets().values()
            .get(spreadsheetId=spreadsheet_id, range=range_name)
            .execute()
        )
        return result.get("values", [])

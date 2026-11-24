import os
from googleapiclient.discovery import build

from core.config import Config
from integrations.google_auth import get_credentials

class GSheetsManager:
    @staticmethod
    def read_spreadsheet() -> list[list[str]]:
        """Fetch raw rows, including the header, from the contact sheet."""
        spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID", Config.SPREADSHEET_ID)
        range_name = os.getenv("GOOGLE_SPREADSHEET_RANGE", Config.SPREADSHEET_RANGE)
        creds = get_credentials(Config.SHEETS_SCOPES)
        service = build("sheets", "v4", credentials=creds)
        result = (
            service.spreadsheets().values()
            .get(spreadsheetId=spreadsheet_id, range=range_name)
            .execute()
        )
        return result.get("values", [])

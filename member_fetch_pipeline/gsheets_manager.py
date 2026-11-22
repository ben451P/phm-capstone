from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from cal_fetch_pipeline.data_structures import Member


class GSheetsManager:
    @staticmethod
    def read_spreadsheet() -> list[Member]:
        """Reads in values"""
        spreadsheet_id = "1KoQE_J6OEkfvVAdfsO2Cy7JdIHNRvZykdYMCdMPKJ44"
        range_name = "A:G"

        creds = Credentials.from_authorized_user_file("./secrets/token.json", ["https://www.googleapis.com/auth/gmail.readonly"])
        try:
            service = build("sheets", "v4", credentials=creds)

            result = (
                service.spreadsheets()
                .values()
                .get(spreadsheetId=spreadsheet_id, range=range_name)
                .execute()
            )
            rows = result.get("values", [])

            members = []
            for item in rows[1:]:
                new_member = Member(
                    first_name=item[0],
                    last_name=item[1],
                    grade_level=item[2],
                    email=item[3],
                    phone_number=item[4]
                )
                members.append(new_member)

            return members
        
        except HttpError as error:
            print(f"An error occurred: {error}")
            return error
import json
from pathlib import Path
import base64
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from core.models import Semester

class GmailManager:
    @staticmethod
    def _build_service():
        token_path = Path(__file__).resolve().parents[1] / "secrets/token.json"
        with open(token_path, "r") as file:
            cd = json.loads(file.read())
            CLIENT_ID, CLIENT_SECRET, REFRESH_TOKEN = cd["client_id"], cd["client_secret"], cd["refresh_token"]

        creds = Credentials(
            token=None,
            refresh_token=REFRESH_TOKEN,
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            token_uri="https://oauth2.googleapis.com/token",
        )
        service = build("gmail", "v1", credentials=creds)
        return service

    @staticmethod
    def _list_messages(service, q, page_size=500):
        """Helper function to list events within a given timeframe"""
        out, token = [], None
        while True:
            resp = service.users().messages().list(
                userId="me", q=q, maxResults=page_size, pageToken=token
            ).execute()
            out.extend(resp.get("messages", []))
            token = resp.get("nextPageToken")
            if not token:
                return out

    # --- fetch an attachment by attachmentId ---
    @staticmethod
    def _get_attachment_bytes(service, msg_id, attachment_id):
        resp = service.users().messages().attachments().get(
            userId="me", messageId=msg_id, id=attachment_id
        ).execute()
        data = resp["data"]
        return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))

    @staticmethod
    def fetch_messages(semester: Semester) -> list[dict]:
        """Fetch raw messages; attachment decoding belongs to EmailParser."""
        service = GmailManager._build_service()
        string_start = semester.start_date.strftime("%Y/%m/%d")
        string_end = semester.end_date.strftime("%Y/%m/%d")
        stubs = GmailManager._list_messages(service, f"after:{string_start} before:{string_end}")
        messages = []
        for stub in stubs:
            messages.append(service.users().messages().get(
                userId="me", id=stub["id"], format="full"
            ).execute())
        return messages

    @staticmethod
    def get_attachment(msg_id, attachment_id):
        service = GmailManager._build_service()
        return GmailManager._get_attachment_bytes(service, msg_id, attachment_id)

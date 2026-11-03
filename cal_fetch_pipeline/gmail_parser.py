import json, io
import base64
from datetime import datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from data_structures import Semester

class GmailParser:
    def _build_service():
        # need global ground truth for path (create glob file)
        with open("./secrets/token.json", "r") as file:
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

    # --- list within timeframe ---
    def _list_messages(service, q, page_size=500):
        out, token = [], None
        while True:
            resp = service.users().messages().list(
                userId="me", q=q, maxResults=page_size, pageToken=token
            ).execute()
            out.extend(resp.get("messages", []))
            token = resp.get("nextPageToken")
            if not token:
                return out

    # --- fetch one full message (== your target JSON) ---
    def _get_message(service, msg_id):
        return service.users().messages().get(
            userId="me", id=msg_id, format="full"
        ).execute()

    # --- fetch an attachment by attachmentId ---
    def _get_attachment_bytes(service, msg_id, attachment_id):
        resp = service.users().messages().attachments().get(
            userId="me", messageId=msg_id, id=attachment_id
        ).execute()
        data = resp["data"]
        return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))

    # --- walk parts, download attachments ---
    def _walk_parts(parts):
        for p in parts or []:
            yield p
            yield from GmailParser._walk_parts(p.get("parts"))

    def scrape_gmail_data(semester: Semester) -> list[io.BytesIO]:
        start_time = semester.start_date
        end_time = semester.end_date
        service = GmailParser._build_service()

        string_start = start_time.strftime("%Y/%m/%d")
        string_end = end_time.strftime("%Y/%m/%d")

        blobs = []

        stubs = GmailParser._list_messages(service, f"after:{string_start} before:{string_end}")
        for stub in stubs:
            msg = GmailParser._get_message(service, stub["id"])
            for part in GmailParser._walk_parts(msg["payload"].get("parts")):
                aid = part.get("body", {}).get("attachmentId")
                if aid:
                    blob = GmailParser._get_attachment_bytes(service, stub["id"], aid)
                    blobs.append(io.BytesIO(blob))

        return blobs
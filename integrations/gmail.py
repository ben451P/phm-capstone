import base64
from datetime import datetime, timedelta, timezone
from googleapiclient.discovery import build

from core.config import Config
from integrations.google_auth import get_credentials

class GmailManager:
    @staticmethod
    def _build_service():
        return build("gmail", "v1", credentials=get_credentials(Config.GMAIL_SCOPES))

    @staticmethod
    def _list_messages(service, q, page_size=Config.GMAIL_PAGE_SIZE):
        """List message IDs within the requested received-time window."""
        out, token = [], None
        while True:
            resp = service.users().messages().list(
                userId=Config.GMAIL_USER_ID, q=q, maxResults=page_size, pageToken=token
            ).execute()
            out.extend(resp.get("messages", []))
            token = resp.get("nextPageToken")
            if not token:
                return out

    @staticmethod
    def _get_attachment_bytes(service, msg_id, attachment_id):
        resp = service.users().messages().attachments().get(
            userId=Config.GMAIL_USER_ID, messageId=msg_id, id=attachment_id
        ).execute()
        data = resp["data"]
        return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))

    @staticmethod
    def fetch_messages(now: datetime | None = None) -> list[dict]:
        """Fetch messages accepted by Gmail during the preceding configured days."""
        if now is None:
            now = datetime.now(timezone.utc)
        if now.utcoffset() is None:
            raise ValueError("The Gmail window requires a timezone-aware datetime")
        now = now.astimezone(timezone.utc)
        start = now - timedelta(days=Config.GMAIL_LOOKBACK_DAYS)
        start_ms, end_ms = int(start.timestamp() * 1000), int(now.timestamp() * 1000)
        # Search in epoch seconds, then enforce precise bounds using internalDate.
        query = f"after:{int(start.timestamp()) - 1} before:{int(now.timestamp()) + 1}"
        service = GmailManager._build_service()
        stubs = GmailManager._list_messages(service, query)
        messages = []
        for stub in stubs:
            message = service.users().messages().get(
                userId=Config.GMAIL_USER_ID, id=stub["id"], format="full"
            ).execute()
            received = int(message["internalDate"])
            if start_ms <= received < end_ms:
                messages.append(message)
        return messages

    @staticmethod
    def get_attachment(msg_id, attachment_id):
        return GmailManager._get_attachment_bytes(GmailManager._build_service(), msg_id, attachment_id)

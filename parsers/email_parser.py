import base64
import io

class EmailParser:
    @staticmethod
    def _walk_parts(parts):
        for part in parts or []:
            yield part
            yield from EmailParser._walk_parts(part.get("parts"))

    @staticmethod
    def parse_email(message: dict, get_attachment) -> list[io.BytesIO]:
        """Extract calendar attachments from any sender, including automated senders."""
        payload = message.get("payload", {})

        calendars = []
        for part in EmailParser._walk_parts([payload]):
            if not (part.get("filename", "").lower().endswith(".ics")
                    or part.get("mimeType") == "text/calendar"):
                continue
            body = part.get("body", {})
            if body.get("attachmentId"):
                blob = get_attachment(message["id"], body["attachmentId"])
            elif body.get("data"):
                data = body["data"]
                blob = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
            else:
                continue
            calendars.append(io.BytesIO(blob))
        return calendars

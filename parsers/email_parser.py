import base64
import io
import re
from html.parser import HTMLParser
from email.utils import getaddresses

from core.models import ScheduleInfo


class _BodyTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.emails = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if tag == "a" and key == "href" and value and value.lower().startswith("mailto:"):
                self.emails.append(value[7:].split("?")[0])
        if tag in {"br", "p", "div", "tr", "li"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"p", "div", "tr", "li"}:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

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

    @staticmethod
    def parse_schedule_info(message: dict, get_attachment) -> ScheduleInfo:
        """Read the schedule heading, classification, and copied email addresses."""
        found = {}
        classifications = set()
        payload = message.get("payload", {})
        copied_emails = {address.strip().casefold() for _, address in getaddresses(
            [header["value"] for header in payload.get("headers", [])
             if header["name"].lower() == "cc"]
        ) if address}
        email_pattern = r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
        pattern = re.compile(
            r"^\s*(?P<last>[^,\n]+),\s*(?P<first>[^,\n]+?)\s+"
            r"(?P<season>Fall|Spring|Summer|Winter)\s+(?P<year>\d{4})"
            r"\s*[-–—][^\n]*",
            re.IGNORECASE | re.MULTILINE
        )
        for part in EmailParser._walk_parts([message.get("payload", {})]):
            mime_type = part.get("mimeType", "").split(";")[0].lower()
            if mime_type not in {"text/plain", "text/html"} or part.get("filename"):
                continue
            body = part.get("body", {})
            if body.get("data"):
                data = body["data"]
                blob = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
            elif body.get("attachmentId"):
                blob = get_attachment(message["id"], body["attachmentId"])
            else:
                continue
            content_type = next((header["value"] for header in part.get("headers", [])
                                 if header["name"].lower() == "content-type"), "")
            charset = re.search(r"charset=[\"']?([^\s;\"']+)", content_type, re.IGNORECASE)
            text = blob.decode(charset.group(1) if charset else "utf-8")
            if mime_type == "text/html":
                parser = _BodyTextParser()
                parser.feed(text)
                text = "".join(parser.parts)
                copied_emails.update(email.casefold() for email in parser.emails)
            text = text.replace("\xa0", " ")
            copied_emails.update(email.casefold() for email in re.findall(email_pattern, text))
            for classification in re.findall(r"Classification\s*:\s*\**\s*([A-Za-z]+)", text, re.IGNORECASE):
                classifications.add(classification.casefold())
            for match in pattern.finditer(text):
                info = ScheduleInfo(
                    first_name=" ".join(match["first"].split()),
                    last_name=" ".join(match["last"].split()),
                    season=match["season"].lower(),
                    year=int(match["year"])
                )
                key = (info.first_name.casefold(), info.last_name.casefold(), info.season, info.year)
                found[key] = info
        if len(found) != 1:
            raise ValueError("Email body must identify exactly one schedule owner and semester")
        info = next(iter(found.values()))
        # Classification is required only for the secondary name lookup.
        info.classification = next(iter(classifications)) if len(classifications) == 1 else ""
        info.copied_emails = tuple(sorted(copied_emails))
        return info

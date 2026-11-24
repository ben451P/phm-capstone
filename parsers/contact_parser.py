from difflib import SequenceMatcher

from core.config import Config
from core.models import Member, ScheduleInfo

class ContactParser:
    @staticmethod
    def parse_contacts(rows: list[list[str]]) -> list[Member]:
        """Parse sheet columns: first name, last name, grade, email, phone."""
        members = []
        for row_number, item in enumerate(rows[1:], start=2):
            if not any(value.strip() for value in item): continue
            item = [value.strip() for value in item]
            item.extend([""] * (5 - len(item)))
            if not item[3]:
                raise ValueError(f"Contact sheet row {row_number} has no email")
            members.append(Member(
                first_name=item[0],
                last_name=item[1],
                grade_level=item[2],
                email=item[3],
                phone_number=item[4]
            ))
        return members

    @staticmethod
    def find_member(info: ScheduleInfo, members: list[Member]) -> Member:
        """Match a copied email first; otherwise match surname/grade and rank first names."""
        emails = {email.strip().casefold() for email in info.copied_emails}
        matches = [member for member in members if member.email.strip().casefold() in emails]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError("Copied email addresses match more than one member")

        if not info.classification:
            raise ValueError("Name lookup requires one Classification value in the email body")
        # Exact equality ignoring only letter case and surrounding whitespace.
        matches = [member for member in members
                   if member.last_name.strip().casefold() == info.last_name.strip().casefold()
                   and (member.grade_level or "").strip().casefold() == info.classification.strip().casefold()]
        if not matches:
            raise ValueError(f"No member matches last name and classification: {info.last_name}, {info.classification}")
        first = info.first_name.strip().casefold()
        ranked = sorted(
            [(SequenceMatcher(None, first, member.first_name.strip().casefold()).ratio(), member)
             for member in matches],
            key=lambda item: item[0], reverse=True
        )
        # Nicknames can differ substantially, so do not apply a full-name threshold.
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < Config.FIRST_NAME_MATCH_MARGIN:
            raise ValueError(f"Ambiguous first-name match for {info.last_name}, {info.first_name}")
        return ranked[0][1]

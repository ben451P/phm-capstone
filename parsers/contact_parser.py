from core.models import Member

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

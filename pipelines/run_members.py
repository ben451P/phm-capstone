from core.config import Config
from core.db import DB_Manager
from core.matching_rules import MEMBER_RULES
from integrations.gsheets import GSheetsManager
from parsers.contact_parser import ContactParser


def main():
    members = ContactParser.parse_contacts(GSheetsManager.read_spreadsheet())
    print(f"Fetched {len(members)} members")
    stored = DB_Manager.upload_data(members, Config.MEMBER_TABLE, MEMBER_RULES)
    print(f"Inserted or updated {len(stored)} members")


if __name__ == "__main__":
    main()

import argparse
from dataclasses import asdict
import json

from core.db import DB_Manager
from core.matching_rules import MEMBER_RULES
from integrations.gsheets import GSheetsManager
from parsers.contact_parser import ContactParser


def main():
    parser = argparse.ArgumentParser(description="Fetch and optionally upload PHM members")
    parser.add_argument("--table", help="Destination table with columns matching core.models.Member")
    args = parser.parse_args()

    members = ContactParser.parse_contacts(GSheetsManager.read_spreadsheet())
    if args.table:
        stored = DB_Manager.upload_data(members, args.table, MEMBER_RULES)
        print(f"Inserted or updated {len(stored)} members")
    else:
        print(json.dumps([asdict(member) for member in members], indent=2))


if __name__ == "__main__":
    main()

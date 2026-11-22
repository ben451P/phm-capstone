import io

from data_structures import Member
# this should be a class to parse the google sheet somehow.
# note: this may be able to be combined with the calendar parser into a Google API
#       this is because we may have to update it through Google Sheets direct pulling
class ContactSheetManager:

    @staticmethod
    def _get_contact_sheet_csv() -> io.BytesIO:
        """Function to retrieve the contact sheet and turn it into a local io csv file"""
        pass

    @staticmethod
    def get_contacts() -> list[Member]:
        """Function that returns a list of PHM members with all of their personal info"""
        pass
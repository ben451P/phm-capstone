from member_fetch_pipeline.gsheets_manager import GSheetsManager
from cal_fetch_pipeline.data_structures import Member
from cal_fetch_pipeline.db_manager import DB_Manager

all_members: list[Member] = GSheetsManager.read_spreadsheet()


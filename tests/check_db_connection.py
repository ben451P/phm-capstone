from core.db import DB_Manager
from core.config import Config


def main():
    print(DB_Manager.read_data(Config.SEMESTER_TABLE))


if __name__ == "__main__":
    main()

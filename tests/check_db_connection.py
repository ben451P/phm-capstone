from core.db import DB_Manager


def main():
    print(DB_Manager.read_data("semester"))


if __name__ == "__main__":
    main()

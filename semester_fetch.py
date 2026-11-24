"""Compatibility entry point for semester discovery."""
from integrations.semester import BASE_URL, get_semester_sessions, get_current_semester


if __name__ == "__main__":
    from pipelines.run_semester import main
    main()

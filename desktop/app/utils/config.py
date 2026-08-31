"""Application configuration, paths, roles and permissions."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "attendance.db"
BACKUP_DIR = DATA_DIR / "backups"
DATA_DIR.mkdir(parents=True, exist_ok=True)
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

APP_NAME = "Attendance Management System"
APP_VERSION = "16.0.0"

DEFAULT_SETTINGS = {
    "language": "English",
    "login_language": "English",
    "theme": "cosmo",
    "output_format": "Excel",
    "fullscreen": "False",
    "bg_color": "#f8fafc",
    "date_format": "gregorian",
    "auto_refresh_sec": "10",
    "late_grace_minutes": "10",
    "notifications": "True",
}

SUPPORTED_LANGUAGES = ("English", "فارسی")
SUPPORTED_THEMES = ("cosmo", "flatly", "darkly", "litera", "minty", "pulse", "sandstone")

ROLE_ADMIN = "admin"
ROLE_HEAD = "head"
ROLE_PROFESSOR = "professor"
ROLE_ASSISTANT = "assistant"  # TA: mark attendance only for assigned classes
ROLE_VIEWER = "viewer"        # read-only reports
ROLE_STUDENT = "student"
ROLE_GUEST = "guest"

ALL_ROLES = (
    ROLE_ADMIN, ROLE_HEAD, ROLE_PROFESSOR, ROLE_ASSISTANT,
    ROLE_VIEWER, ROLE_STUDENT, ROLE_GUEST,
)

PERM = {
    "manage_users": "manage_users",
    "manage_classes": "manage_classes",
    "manage_students": "manage_students",
    "take_attendance": "take_attendance",
    "view_all_history": "view_all_history",
    "view_own_history": "view_own_history",
    "export": "export",
    "delete_data": "delete_data",
    "change_settings": "change_settings",
    "guest_mark": "guest_mark",
    "view_audit": "view_audit",
    "backup": "backup",
}

ROLE_PERMISSIONS = {
    ROLE_ADMIN: set(PERM.values()),
    ROLE_HEAD: {
        PERM["manage_classes"],
        PERM["manage_students"],
        PERM["take_attendance"],
        PERM["view_all_history"],
        PERM["export"],  # attendance reports only, not full DB
        PERM["change_settings"],
        # no audit, no backup/restore/wipe
    },
    ROLE_STUDENT: {
        PERM["view_own_history"],
    },
    ROLE_PROFESSOR: {
        PERM["manage_students"],
        PERM["take_attendance"],
        PERM["view_all_history"],
        PERM["export"],
        PERM["change_settings"],
    },
    ROLE_ASSISTANT: {
        PERM["take_attendance"],
        PERM["view_all_history"],
    },
    ROLE_VIEWER: {
        PERM["view_all_history"],
        PERM["export"],
    },
    ROLE_GUEST: {
        # view-only: class counts + censored student list (no mark, no export)
    },
}

ATTENDANCE_STATUSES = ("Present", "Absent", "Late", "Excused")

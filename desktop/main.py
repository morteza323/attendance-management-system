#!/usr/bin/env python3
"""
Attendance Management System v4.0
Bachelor's Final Project (2024) – Advanced modular edition

Features:
  • First-run admin setup / Register / Login / Guest
  • Role-based access (Admin, Head, Professor, Guest)
  • Class & Student management (CRUD + bulk import)
  • Two attendance modes: sequential from list + manual entry
  • Per-student history & statistics
  • Export Excel / HTML
  • Bilingual UI (English / فارسی)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.database import Database
from app.ui.auth import AuthWindow
from app.ui.main_app import MainApp
from app.utils.config import DEFAULT_SETTINGS
from app.utils.i18n import Translator


def main() -> None:
    db = Database()
    stored = db.load_settings()
    # Login screen language is global (admin-controlled)
    login_lang = stored.get("login_language") or stored.get("language") or DEFAULT_SETTINGS["language"]
    translator = Translator(login_lang)

    def on_auth_success(user: dict) -> None:
        app = MainApp(user=user, db=db)
        app.run()

    auth = AuthWindow(db=db, translator=translator, on_success=on_auth_success)
    auth.run()


if __name__ == "__main__":
    main()

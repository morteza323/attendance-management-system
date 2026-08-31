# Attendance Management System

**Version 16.0** · Portable · Offline-first · Windows-friendly

A modular **desktop + optional web + optional local API** attendance platform.  
Originally a **bachelor’s final project (2024)**, expanded into a multi-role system for local schools, departments, and academic portfolios.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Screenshots

| Login | Dashboard |
|:---:|:---:|
| ![Login](docs/screenshots/login%20page%20.png) | ![Dashboard](docs/screenshots/dashbord%20of%20admin.png) |

| Take attendance | Users |
|:---:|:---:|
| ![Attendance](docs/screenshots/take%20attendance%20tab%20of%20admin.png) | ![Users](docs/screenshots/users%20tab%20of%20admin.png) |

| Persian / Head | Dark theme |
|:---:|:---:|
| ![Persian](docs/screenshots/head%20group%20user%20and%20persian%20lang.png) | ![Dark](docs/screenshots/professor%20with%20dark%20theme%20setting.png) |

More images: [docs/screenshots](docs/screenshots).

---

## Goal

A **fully local** attendance tool that:

- Runs on a normal PC (no required cloud, GPS, or RFID)
- Supports **roles**: Admin, Head, Professor, Assistant, Viewer, Student, Guest
- Handles classes, students, sessions, reports, leaves, and academic terms
- Stays **portable** with SQLite (+ optional JSON sync and local FastAPI)

---

## Features

- **RBAC** with department and class scoping
- Attendance sessions (list + manual), history, monthly calendar
- Configurable rules (absence warnings, late threshold, login lockout)
- Reports: Excel, HTML, PDF
- Import: text, Excel batch, departments, professors
- Bilingual EN/FA autocomplete (subjects, departments, first names)
- Per-user language and theme
- Seed / Undo seed demo data (admin)
- Optional FastAPI sharing the same SQLite DB

---

## Default credentials

### First run
1. Empty database → **Create Admin**
2. You choose username and password (no fixed default admin password)

### After Seed (admin → Settings)
| Account type | Password |
|--------------|----------|
| Seeded staff (professor, head, …) | `demo123` |
| Imported professors | `prof123` |

- **Guest:** Guest button on login (no password)
- **Student portal:** name = username, student ID code = password

---

## Install

```text
pip install -r requirements.txt

Run Desktop
From project root:
textpython launcher.py
Or:
textcd desktop
python main.py
Windows: double-click START.bat.

Run Web (offline)
Open web/index.html in a browser.

Optional: import JSON sync produced by the desktop admin tools.

Run optional local API
textpip install fastapi uvicorn
uvicorn server.app:app --host 127.0.0.1 --port 8000
Endpoints: /health, /login, /classes, /students, /attendance, /stats

Desktop works without this server.

Excel batch template
Sheet Classes: name, code, description, department

Sheet Students: student_id, name, class_name (or class_code)

Project layout
textattendance-management-system/
├── launcher.py
├── START.bat / START.ps1 / START.sh
├── requirements.txt
├── desktop/          # Tk + ttkbootstrap app
├── server/           # Optional FastAPI
├── web/              # Offline web client
├── docs/screenshots/
└── assets/
Note: desktop/data/attendance.db is runtime data only (gitignored).

Autocomplete dictionaries live in desktop/app/utils/ (code), not in the DB.

Deleting the DB resets to first-run admin setup.

License
MIT — see LICENSE [blocked].
Bachelor project (2024) → modular v16 for portfolio and further academic work.


Author note
Bachelor project (2024), iteratively developed into a modular v16 codebase for portfolio and further academic work.
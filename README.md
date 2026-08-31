# Attendance Management System

**Version 16.0** · Portable · Offline-first · Windows-friendly

A modular **desktop + optional web + optional local API** attendance platform.  
Originally built as a **bachelor’s final project (2024)** and expanded into a multi-role, department-scoped system suitable for local schools, departments, and academic portfolios (GitHub / master’s applications).

---

## Goal

Provide a **fully local** attendance solution that:

- Runs on a normal Windows PC without mandatory internet, cloud, RFID, or GPS
- Supports **roles and permissions** (admin, department head, professor, assistant, viewer, student, guest)
- Lets staff mark attendance quickly (list or manual), export reports, and manage classes/students/departments
- Stays **portable**: SQLite database, optional JSON sync, optional local FastAPI server for multi-user demos

This is **software-centric**: strong UX, rules, audit, and structure — not a hardware terminal product.

---

## Features

| Area | What you get |
|------|----------------|
| **Roles** | Admin · Head (department-scoped) · Professor · Assistant · Viewer · Student portal · Guest (read-only, masked IDs) |
| **People & org** | Departments, classes, students (first + optional last name), professor↔class assignment, head↔department |
| **Attendance** | Session flow, mark present/absent/late/excused, history, monthly calendar |
| **Rules** | Configurable: warn after N absences · late threshold · lock after N failed logins |
| **Reports** | Excel · HTML · PDF (header + summary) |
| **Import** | Students (text/file) · Excel batch (classes + students) · departments · professors |
| **UX** | Bilingual EN/FA autocomplete (subjects, departments, first names) · arrow-key suggestions · per-user language & theme · sortable tables |
| **Terms** | Academic term codes (e.g. `40502` → 1405 Spring) with auto-detect from system date |
| **Admin tools** | Seed random demo data + **Undo last seed** · backup/restore DB · wipe · audit log (filterable) |
| **Sync** | JSON export/import · auto-export for web (`desktop/data/sync/`) |
| **Optional API** | FastAPI on the **same SQLite file** for multi-client demos |

---

## Default credentials & first run

### First launch

1. If the database is empty, the app shows **Create Admin** (first-run).
2. Choose your own **username** and **password** — that account is the system admin.

There is **no fixed default admin password** after first setup. You define it.

### Demo / seeded accounts

If you use **Settings → Seed random demo data** (admin only):

| Kind | Default password | Notes |
|------|------------------|--------|
| Seeded professors / assistants / heads / viewers | `demo123` | Random usernames like `maria42` |
| Imported professors (Users → Import Professors) | `prof123` | Lines: `username,Full Name` or full name only |

- **Guest:** use the Guest button on the login screen (no password).
- **Student portal:** username = student **name**, password = student **ID code**.

After seed, you can **Undo last seed** (restores DB snapshot — then **restart** the app).

---

## How the app works (short)

1. **Admin** creates departments, classes, users; assigns departments and classes.
2. **Head** manages only their department’s teachers/classes.
3. **Professor / Assistant** only see assigned classes and mark attendance there.
4. **Viewer** read-only; **Guest** sees limited, masked data.
5. **Student** logs in with name + code and sees personal attendance history.
6. Data lives in **local SQLite**; reports export to files; optional JSON sync feeds the web client.

---

## Requirements

- Python **3.10+** (3.11–3.14 OK)
- Windows 10/11 recommended (Linux/macOS with Tk also fine)
- Install deps:

```bash
pip install -r requirements.txt

Run — Desktop
Bash# From project root (recommended)
python launcher.py

# Or directly
cd desktop
python main.py
On Windows you can double-click START.bat.

Run — Web (offline)
Open in a browser:
textweb/index.html
Import/sync JSON from the desktop admin tools when you want shared demo data. No required backend.

Run — Optional local API (multi-user demo)
Shares the same SQLite database as the desktop app.
Bashpip install fastapi uvicorn
# From project root
uvicorn server.app:app --host 127.0.0.1 --port 8000
Useful endpoints:

GET  /health
POST /login — JSON body: {"username":"...","password":"..."}
GET  /classes
GET  /students
GET  /attendance
GET  /stats

Desktop works fully without this server.

Excel batch import
Students → Excel Batch

















SheetColumnsClassesname, code, description, departmentStudentsstudent_id, name, class_name (or class_code)

Project layout
textattendance-management-system/
├── launcher.py
├── START.bat / START.ps1 / START.sh
├── requirements.txt
├── README.md
├── LICENSE
├── assets/app_icon.png
├── desktop/
│   ├── main.py
│   └── app/
│       ├── database.py
│       ├── ui/
│       ├── services/
│       └── utils/
├── server/
│   └── app.py
├── web/
└── docs/

Security notes

Passwords are hashed in the local SQLite DB (trust model = local machine / lab).
Failed logins can lock an account after N attempts (admin Settings → Attendance rules).
Choose a strong admin password on first run.
Not a multi-tenant cloud SaaS — aimed at local / department / portfolio use.


License
MIT — see LICENSE.

Author note
Bachelor project (2024), iteratively developed into a modular v16 codebase for portfolio and further academic work.
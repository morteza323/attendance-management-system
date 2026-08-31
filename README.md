# Attendance Management System (Desktop + Web)

**Version 11.2** · Portable · Offline-first · Windows-friendly

A professional attendance system built as a bachelor’s project (2024) and evolved into a modular multi-role application suitable for academic portfolios and local school/department use.

## Features

- **Roles:** Admin, Head (department-scoped), Professor, Assistant, Viewer, Student, Guest
- **Classes & departments** with bilingual subject/department autocomplete
- **Students** with first/last name, ID, class assignment, import (text / Excel batch)
- **Attendance sessions** (list-based + manual) and history export (Excel / HTML / PDF)
- **Calendar** monthly view, **Leaves**, **Academic terms**
- **Dashboard** stats + 14-day chart + professor workload (admin)
- **JSON sync** Desktop ↔ Web · optional auto-export every 5 minutes (admin)
- **Seed / Undo seed** for demo data (admin)
- **Per-user language & theme** · Persian RTL-friendly labels · app icon

## Quick start

```bash
# Install
pip install -r requirements.txt

# Desktop
python launcher.py
# or
cd desktop && python main.py

# Web (open in browser)
# web/index.html
```

Default admin (first run): created on first register, or use your existing admin account.

## Excel batch template

| Sheet `Classes` | name | code | description | department |
| Sheet `Students` | student_id | name | class_name |

## Project layout

```
attendance-management-system/
  launcher.py          # GUI launcher
  desktop/             # Tk / ttkbootstrap app
    app/database.py
    app/ui/
    app/services/
    app/utils/
  web/                 # Offline IndexedDB web client
  docs/
  assets/app_icon.png
```

## License

MIT — see `LICENSE`.

# Architecture Notes

## Desktop Application

Layered design:

```
┌─────────────────────────────────────┐
│              UI Layer               │
│  login.py · main_window.py · settings│
└─────────────────┬───────────────────┘
                  │
┌─────────────────▼───────────────────┐
│           Services Layer            │
│  AttendanceService · ExportService  │
└─────────────────┬───────────────────┘
                  │
┌─────────────────▼───────────────────┐
│            Data Layer               │
│         Database (SQLite)           │
└─────────────────────────────────────┘
```

- **UI** never talks to SQLite directly.
- **Services** encapsulate business rules (validation, absence counting, export formatting).
- **Database** owns schema, connections, and raw queries.
- **i18n** is centralized in `utils/i18n.py`.
- **Config** (paths, defaults, roles) lives in `utils/config.py`.

## Web Application

Pure client-side SPA-style page:

- `index.html` – structure
- `css/styles.css` – presentation
- `js/app.js` – IndexedDB + event handlers + i18n

No build step required.

## Security Notes (Academic Scope)

- Passwords are stored in plaintext for simplicity (demo only).
- For any real deployment, use proper hashing (bcrypt/argon2), HTTPS, and server-side auth.
- RBAC is enforced only in the desktop UI layer.

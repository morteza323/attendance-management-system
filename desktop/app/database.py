"""
SQLite data layer v4 – users (lock), classes, students, sessions, attendance, audit.
"""

from __future__ import annotations

import hashlib
import random
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple

from app.utils.config import BACKUP_DIR, DB_PATH, ROLE_ADMIN


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def generate_code(digits: int = 5) -> str:
    """Random numeric code, e.g. 5-digit."""
    lo = 10 ** (digits - 1)
    hi = (10 ** digits) - 1
    return str(random.randint(lo, hi))


class Database:
    def __init__(self, db_path: str | None = None):
        self.db_path = str(db_path or DB_PATH)
        self._init_schema()

    @contextmanager
    def connection(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connection() as conn:
            c = conn.cursor()
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    is_locked INTEGER DEFAULT 0,
                    preferred_language TEXT DEFAULT 'English',
                    preferred_theme TEXT DEFAULT 'cosmo',
                    failed_attempts INTEGER DEFAULT 0,
                    department_id INTEGER,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS departments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    code TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS classes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE,
                    name TEXT NOT NULL,
                    description TEXT,
                    department_id INTEGER,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (department_id) REFERENCES departments(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    class_id INTEGER,
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    class_id INTEGER,
                    session_date TEXT NOT NULL,
                    title TEXT,
                    created_by TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER,
                    student_id INTEGER,
                    student_name TEXT,
                    status TEXT NOT NULL,
                    marked_by TEXT,
                    marked_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT,
                    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor TEXT,
                    action TEXT NOT NULL,
                    entity TEXT,
                    entity_id TEXT,
                    detail TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS academic_terms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    start_date TEXT,
                    end_date TEXT,
                    is_current INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS leave_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER,
                    student_name TEXT,
                    start_date TEXT NOT NULL,
                    end_date TEXT NOT NULL,
                    reason TEXT,
                    status TEXT DEFAULT 'Pending',
                    created_by TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            # Migrations for older DBs (safe ALTER)
            cols = {r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()}
            for col, decl in [
                ("is_locked", "INTEGER DEFAULT 0"),
                ("preferred_language", "TEXT DEFAULT 'English'"),
                ("preferred_theme", "TEXT DEFAULT 'cosmo'"),
                ("failed_attempts", "INTEGER DEFAULT 0"),
            ]:
                if col not in cols:
                    try:
                        c.execute(f"ALTER TABLE users ADD COLUMN {col} {decl}")
                    except sqlite3.OperationalError:
                        pass

            # Teacher <-> class assignments
            c.execute(
                """
                CREATE TABLE IF NOT EXISTS teacher_classes (
                    username TEXT NOT NULL,
                    class_id INTEGER NOT NULL,
                    PRIMARY KEY (username, class_id),
                    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
                )
                """
            )

            c.execute(
                """
                CREATE TABLE IF NOT EXISTS academic_terms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    start_date TEXT,
                    end_date TEXT,
                    is_current INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            c.execute(
                """
                CREATE TABLE IF NOT EXISTS departments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    code TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            # department_id on classes / users
            ccols = {r[1] for r in c.execute("PRAGMA table_info(classes)").fetchall()}
            if "department_id" not in ccols:
                try:
                    c.execute("ALTER TABLE classes ADD COLUMN department_id INTEGER")
                except sqlite3.OperationalError:
                    pass
            ucols = {r[1] for r in c.execute("PRAGMA table_info(users)").fetchall()}
            if "department_id" not in ucols:
                try:
                    c.execute("ALTER TABLE users ADD COLUMN department_id INTEGER")
                except sqlite3.OperationalError:
                    pass

    def log_audit(
        self,
        actor: str,
        action: str,
        entity: str = "",
        entity_id: str = "",
        detail: str = "",
    ) -> None:
        with self.connection() as conn:
            conn.execute(
                """
                INSERT INTO audit_log (actor, action, entity, entity_id, detail)
                VALUES (?, ?, ?, ?, ?)
                """,
                (actor, action, entity, str(entity_id), detail),
            )

    def list_audit(self, limit: int = 200, actor: str = "") -> List[Dict]:
        with self.connection() as conn:
            if actor:
                rows = conn.execute(
                    """
                    SELECT * FROM audit_log WHERE actor=?
                    ORDER BY id DESC LIMIT ?
                    """,
                    (actor, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    # ── First-run / Users ──────────────────────────────────────────
    def user_count(self) -> int:
        with self.connection() as conn:
            return conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]

    def is_first_run(self) -> bool:
        return self.user_count() == 0

    def create_user(
        self,
        username: str,
        password: str,
        full_name: str,
        role: str,
        actor: str = "system",
        department_id: int | None = None,
    ) -> Tuple[bool, str]:
        username = username.strip().lower()
        if not username or not password or not full_name:
            return False, "fields_required"
        if len(password) < 4:
            return False, "password_too_short"
        try:
            with self.connection() as conn:
                conn.execute(
                    """
                    INSERT INTO users
                        (username, password_hash, full_name, role, is_locked, department_id)
                    VALUES (?, ?, ?, ?, 0, ?)
                    """,
                    (username, _hash(password), full_name.strip(), role, department_id),
                )
            self.log_audit(actor, "create_user", "user", username, f"role={role}")
            return True, "register_success"
        except sqlite3.IntegrityError:
            return False, "username_taken"

    def authenticate(self, username: str, password: str, max_attempts: int = 5) -> Optional[Dict[str, Any]]:
        username = username.strip().lower()
        # Ensure column exists (older portable DBs)
        try:
            with self.connection() as conn:
                cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
                if "failed_attempts" not in cols:
                    conn.execute("ALTER TABLE users ADD COLUMN failed_attempts INTEGER DEFAULT 0")
        except Exception:
            pass

        with self.connection() as conn:
            # Prefer full select; fall back if schema still incomplete
            try:
                row = conn.execute(
                    """
                    SELECT id, username, full_name, role, is_locked, preferred_language, preferred_theme,
                           department_id, password_hash,
                           COALESCE(failed_attempts, 0) AS failed_attempts
                    FROM users WHERE username=?
                    """,
                    (username,),
                ).fetchone()
            except sqlite3.OperationalError:
                row = conn.execute(
                    """
                    SELECT id, username, full_name, role, is_locked, preferred_language, preferred_theme,
                           department_id, password_hash
                    FROM users WHERE username=?
                    """,
                    (username,),
                ).fetchone()
            if not row:
                return None
            d = dict(row)
            if d.get("is_locked"):
                return {"_locked": True, "username": username}
            if d.get("password_hash") == _hash(password):
                try:
                    conn.execute("UPDATE users SET failed_attempts=0 WHERE username=?", (username,))
                except Exception:
                    pass
                d.pop("password_hash", None)
                d.pop("failed_attempts", None)
                return d
            # failed password
            attempts = int(d.get("failed_attempts") or 0) + 1
            try:
                if attempts >= max_attempts:
                    try:
                        conn.execute(
                            "UPDATE users SET failed_attempts=?, is_locked=1 WHERE username=?",
                            (attempts, username),
                        )
                    except sqlite3.OperationalError:
                        conn.execute("UPDATE users SET is_locked=1 WHERE username=?", (username,))
                    self.log_audit(username, "auto_lock", "user", username, f"attempts={attempts}")
                    return {"_locked": True, "username": username}
                try:
                    conn.execute(
                        "UPDATE users SET failed_attempts=? WHERE username=?",
                        (attempts, username),
                    )
                except sqlite3.OperationalError:
                    pass
            except Exception:
                pass
            return None


    def authenticate_student(self, name: str, student_code: str) -> Optional[Dict[str, Any]]:
        """Student portal: username = name, password = student_id code."""
        name = (name or "").strip()
        code = (student_code or "").strip()
        if not name or not code:
            return None
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT id, student_id, name, class_id FROM students
                WHERE student_id = ? AND LOWER(name) = LOWER(?)
                """,
                (code, name),
            ).fetchone()
            if not row:
                # also try exact name match only with code
                row = conn.execute(
                    "SELECT id, student_id, name, class_id FROM students WHERE student_id = ?",
                    (code,),
                ).fetchone()
                if not row:
                    return None
                # if name provided, require partial match
                if name.lower() not in (row["name"] or "").lower() and (row["name"] or "").lower() not in name.lower():
                    if (row["name"] or "").strip().lower() != name.lower():
                        return None
            return {
                "id": row["id"],
                "username": f"student:{row['student_id']}",
                "full_name": row["name"],
                "role": "student",
                "student_pk": row["id"],
                "student_id": row["student_id"],
                "class_id": row["class_id"],
                "is_locked": 0,
                "preferred_language": "English",
                "preferred_theme": "cosmo",
                "department_id": None,
            }

    def change_password(self, username: str, old: str, new: str) -> bool:

        with self.connection() as conn:
            row = conn.execute(
                "SELECT id FROM users WHERE username=? AND password_hash=?",
                (username.strip().lower(), _hash(old)),
            ).fetchone()
            if not row:
                return False
            conn.execute(
                "UPDATE users SET password_hash=? WHERE id=?",
                (_hash(new), row["id"]),
            )
            return True

    def list_users(self) -> List[Dict]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, username, full_name, role, is_locked, department_id, created_at
                FROM users ORDER BY id
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def set_user_locked(self, user_id: int, locked: bool, actor: str = "admin") -> None:
        with self.connection() as conn:
            conn.execute(
                "UPDATE users SET is_locked=? WHERE id=?",
                (1 if locked else 0, user_id),
            )
        self.log_audit(actor, "lock_user" if locked else "unlock_user", "user", str(user_id))

    def update_user_role(self, user_id: int, role: str, actor: str = "admin") -> None:
        with self.connection() as conn:
            conn.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
        self.log_audit(actor, "change_role", "user", str(user_id), f"role={role}")

    def delete_user(self, user_id: int, actor: str = "admin") -> None:
        with self.connection() as conn:
            row = conn.execute("SELECT username FROM users WHERE id=?", (user_id,)).fetchone()
            conn.execute("DELETE FROM users WHERE id=?", (user_id,))
        self.log_audit(actor, "delete_user", "user", str(user_id), row["username"] if row else "")

    def reset_user_password(self, user_id: int, new_password: str, actor: str = "admin") -> None:
        with self.connection() as conn:
            conn.execute(
                "UPDATE users SET password_hash=? WHERE id=?",
                (_hash(new_password), user_id),
            )
        self.log_audit(actor, "reset_password", "user", str(user_id))


    def set_user_language(self, username: str, language: str) -> None:
        with self.connection() as conn:
            conn.execute(
                "UPDATE users SET preferred_language=? WHERE username=?",
                (language, username.strip().lower()),
            )

    def get_user_language(self, username: str) -> str:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT preferred_language FROM users WHERE username=?",
                (username.strip().lower(),),
            ).fetchone()
            return (row["preferred_language"] if row and row["preferred_language"] else "English")

    def set_user_theme(self, username: str, theme: str) -> None:
        with self.connection() as conn:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
            if "preferred_theme" not in cols:
                try:
                    conn.execute("ALTER TABLE users ADD COLUMN preferred_theme TEXT DEFAULT 'cosmo'")
                except sqlite3.OperationalError:
                    pass
            conn.execute(
                "UPDATE users SET preferred_theme=? WHERE username=?",
                (theme, username.strip().lower()),
            )

    def get_user_theme(self, username: str) -> str:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT preferred_theme FROM users WHERE username=?",
                (username.strip().lower(),),
            ).fetchone()
            return (row["preferred_theme"] if row and row["preferred_theme"] else "cosmo")


    def assign_teacher_class(self, username: str, class_id: int, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO teacher_classes (username, class_id) VALUES (?, ?)",
                (username.strip().lower(), class_id),
            )
        if actor:
            self.log_audit(actor, "assign_class", "teacher_classes", f"{username}:{class_id}")

    def unassign_teacher_class(self, username: str, class_id: int, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute(
                "DELETE FROM teacher_classes WHERE username=? AND class_id=?",
                (username.strip().lower(), class_id),
            )
        if actor:
            self.log_audit(actor, "unassign_class", "teacher_classes", f"{username}:{class_id}")

    def list_teacher_class_ids(self, username: str) -> list:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT class_id FROM teacher_classes WHERE username=?",
                (username.strip().lower(),),
            ).fetchall()
            return [r["class_id"] for r in rows]

    def list_teachers_for_class(self, class_id: int) -> list:
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT username FROM teacher_classes WHERE class_id=?",
                (class_id,),
            ).fetchall()
            return [r["username"] for r in rows]

    def set_teacher_classes(self, username: str, class_ids: list, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute(
                "DELETE FROM teacher_classes WHERE username=?",
                (username.strip().lower(),),
            )
            for cid in class_ids:
                conn.execute(
                    "INSERT OR IGNORE INTO teacher_classes (username, class_id) VALUES (?, ?)",
                    (username.strip().lower(), int(cid)),
                )
        if actor:
            self.log_audit(actor, "set_teacher_classes", "teacher_classes", username, str(class_ids))


    def add_department(self, name: str, code: str = "", actor: str = "") -> int:
        with self.connection() as conn:
            cur = conn.execute(
                "INSERT INTO departments (name, code) VALUES (?, ?)",
                (name.strip(), (code or "").strip() or None),
            )
            did = cur.lastrowid
        if actor:
            self.log_audit(actor, "create_department", "department", str(did), name)
        return did

    def list_departments(self) -> List[Dict]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM departments ORDER BY name").fetchall()
            return [dict(r) for r in rows]

    def delete_department(self, dept_id: int, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM departments WHERE id=?", (dept_id,))
        if actor:
            self.log_audit(actor, "delete_department", "department", str(dept_id))

    def set_user_department(self, user_id: int, department_id: Optional[int], actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute(
                "UPDATE users SET department_id=? WHERE id=?",
                (department_id, user_id),
            )
        if actor:
            self.log_audit(actor, "set_user_department", "user", str(user_id), str(department_id))

    def list_users_in_department(self, department_id: int) -> List[Dict]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, username, full_name, role, is_locked, department_id, created_at
                FROM users WHERE department_id=? ORDER BY id
                """,
                (department_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def unique_student_id(self) -> str:
        for _ in range(50):
            code = generate_code(5)
            with self.connection() as conn:
                exists = conn.execute(
                    "SELECT 1 FROM students WHERE student_id=?", (code,)
                ).fetchone()
            if not exists:
                return code
        return generate_code(6)

    def unique_class_code(self) -> str:
        for _ in range(50):
            code = generate_code(5)
            with self.connection() as conn:
                exists = conn.execute(
                    "SELECT 1 FROM classes WHERE code=?", (code,)
                ).fetchone()
            if not exists:
                return code
        return generate_code(6)

    # ── Settings ───────────────────────────────────────────────────
    def load_settings(self) -> Dict[str, str]:
        with self.connection() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
            return {r["key"]: r["value"] for r in rows}

    def save_settings(self, data: Dict[str, str]) -> None:
        with self.connection() as conn:
            for k, v in data.items():
                conn.execute(
                    "REPLACE INTO settings (key, value) VALUES (?, ?)", (k, str(v))
                )

    # ── Classes ────────────────────────────────────────────────────
    def add_class(
        self,
        name: str,
        code: str = "",
        description: str = "",
        actor: str = "",
        department_id: int | None = None,
    ) -> int:
        code = (code or "").strip() or self.unique_class_code()
        with self.connection() as conn:
            cur = conn.execute(
                "INSERT INTO classes (name, code, description, department_id) VALUES (?, ?, ?, ?)",
                (name.strip(), code, description.strip(), department_id),
            )
            cid = cur.lastrowid
        if actor:
            self.log_audit(actor, "create_class", "class", str(cid), name)
        return cid

    def update_class(
        self,
        class_id: int,
        name: str,
        code: str,
        description: str,
        actor: str = "",
        department_id: int | None = None,
    ) -> None:
        with self.connection() as conn:
            if department_id is not None:
                conn.execute(
                    "UPDATE classes SET name=?, code=?, description=?, department_id=? WHERE id=?",
                    (name.strip(), (code or "").strip() or None, description.strip(), department_id, class_id),
                )
            else:
                conn.execute(
                    "UPDATE classes SET name=?, code=?, description=? WHERE id=?",
                    (name.strip(), (code or "").strip() or None, description.strip(), class_id),
                )
        if actor:
            self.log_audit(actor, "update_class", "class", str(class_id), name)

    def delete_class(self, class_id: int, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM classes WHERE id=?", (class_id,))
        if actor:
            self.log_audit(actor, "delete_class", "class", str(class_id))

    def list_classes(self) -> List[Dict]:
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT c.*, COUNT(s.id) AS student_count, d.name AS department_name
                FROM classes c
                LEFT JOIN students s ON s.class_id = c.id
                LEFT JOIN departments d ON d.id = c.department_id
                GROUP BY c.id
                ORDER BY c.name
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_class(self, class_id: int) -> Optional[Dict]:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM classes WHERE id=?", (class_id,)).fetchone()
            return dict(row) if row else None

    # ── Students ───────────────────────────────────────────────────
    def add_student(
        self,
        student_id: str,
        name: str,
        class_id: Optional[int] = None,
        notes: str = "",
        actor: str = "",
    ) -> Tuple[bool, str]:
        sid = (student_id or "").strip() or self.unique_student_id()
        try:
            with self.connection() as conn:
                conn.execute(
                    """
                    INSERT INTO students (student_id, name, class_id, notes)
                    VALUES (?, ?, ?, ?)
                    """,
                    (sid, name.strip(), class_id, notes.strip()),
                )
            if actor:
                self.log_audit(actor, "create_student", "student", sid, name)
            return True, "student_saved"
        except sqlite3.IntegrityError:
            return False, "Student ID already exists"

    def update_student(
        self,
        pk: int,
        student_id: str,
        name: str,
        class_id: Optional[int],
        notes: str = "",
        actor: str = "",
    ) -> Tuple[bool, str]:
        try:
            with self.connection() as conn:
                conn.execute(
                    """
                    UPDATE students SET student_id=?, name=?, class_id=?, notes=?
                    WHERE id=?
                    """,
                    (student_id.strip(), name.strip(), class_id, notes.strip(), pk),
                )
            if actor:
                self.log_audit(actor, "update_student", "student", str(pk), name)
            return True, "student_saved"
        except sqlite3.IntegrityError:
            return False, "Student ID already exists"

    def delete_student(self, pk: int, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM students WHERE id=?", (pk,))
        if actor:
            self.log_audit(actor, "delete_student", "student", str(pk))

    def list_students(self, class_id: Optional[int] = None, query: str = "") -> List[Dict]:
        with self.connection() as conn:
            sql = """
                SELECT s.*, c.name AS class_name
                FROM students s
                LEFT JOIN classes c ON c.id = s.class_id
                WHERE 1=1
            """
            params: list = []
            if class_id:
                sql += " AND s.class_id=?"
                params.append(class_id)
            if query.strip():
                sql += " AND (s.name LIKE ? OR s.student_id LIKE ?)"
                q = f"%{query.strip()}%"
                params.extend([q, q])
            sql += " ORDER BY s.name"
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def get_student(self, pk: int) -> Optional[Dict]:
        with self.connection() as conn:
            row = conn.execute(
                """
                SELECT s.*, c.name AS class_name
                FROM students s LEFT JOIN classes c ON c.id = s.class_id
                WHERE s.id=?
                """,
                (pk,),
            ).fetchone()
            return dict(row) if row else None

    def bulk_import_students(self, lines: List[str], class_id: Optional[int] = None, actor: str = "") -> int:
        count = 0
        with self.connection() as conn:
            for line in lines:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = [p.strip() for p in line.replace("\t", ",").split(",")]
                if len(parts) < 2:
                    continue
                sid, name = parts[0], parts[1]
                if not sid:
                    sid = self.unique_student_id()
                try:
                    conn.execute(
                        "INSERT INTO students (student_id, name, class_id) VALUES (?, ?, ?)",
                        (sid, name, class_id),
                    )
                    count += 1
                except sqlite3.IntegrityError:
                    continue
        if actor and count:
            self.log_audit(actor, "bulk_import_students", "student", "", f"count={count}")
        return count

    # ── Sessions & Attendance ──────────────────────────────────────
    def create_session(
        self,
        class_id: Optional[int],
        session_date: str,
        title: str = "",
        created_by: str = "",
    ) -> int:
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO sessions (class_id, session_date, title, created_by)
                VALUES (?, ?, ?, ?)
                """,
                (class_id, session_date, title, created_by),
            )
            return cur.lastrowid

    def mark_attendance(
        self,
        session_id: Optional[int],
        student_pk: Optional[int],
        student_name: str,
        status: str,
        marked_by: str = "",
        notes: str = "",
        session_date: Optional[str] = None,
    ) -> int:
        with self.connection() as conn:
            if session_id is None:
                date = session_date or datetime.now().strftime("%Y-%m-%d")
                cur = conn.execute(
                    """
                    INSERT INTO sessions (class_id, session_date, title, created_by)
                    VALUES (NULL, ?, 'Manual', ?)
                    """,
                    (date, marked_by),
                )
                session_id = cur.lastrowid
            cur = conn.execute(
                """
                INSERT INTO attendance
                    (session_id, student_id, student_name, status, marked_by, notes)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, student_pk, student_name.strip(), status, marked_by, notes),
            )
            return cur.lastrowid

    def update_attendance_status(
        self, record_id: int, new_status: str, actor: str, old_status: str = ""
    ) -> None:
        with self.connection() as conn:
            conn.execute(
                "UPDATE attendance SET status=? WHERE id=?",
                (new_status, record_id),
            )
        self.log_audit(
            actor,
            "correct_attendance",
            "attendance",
            str(record_id),
            f"{old_status} -> {new_status}",
        )

    def list_attendance(
        self,
        student_pk: Optional[int] = None,
        class_id: Optional[int] = None,
        date_from: str = "",
        date_to: str = "",
        query: str = "",
    ) -> List[Dict]:
        with self.connection() as conn:
            sql = """
                SELECT a.id, a.status, a.marked_by, a.marked_at, a.notes,
                       a.student_name, a.student_id AS student_pk,
                       s.student_id AS student_code, s.name AS sname,
                       sess.session_date, sess.title AS session_title,
                       c.name AS class_name, c.id AS class_id
                FROM attendance a
                LEFT JOIN sessions sess ON sess.id = a.session_id
                LEFT JOIN students s ON s.id = a.student_id
                LEFT JOIN classes c ON c.id = sess.class_id
                WHERE 1=1
            """
            params: list = []
            if student_pk:
                sql += " AND a.student_id=?"
                params.append(student_pk)
            if class_id:
                sql += " AND sess.class_id=?"
                params.append(class_id)
            if date_from:
                sql += " AND sess.session_date >= ?"
                params.append(date_from)
            if date_to:
                sql += " AND sess.session_date <= ?"
                params.append(date_to)
            if query.strip():
                sql += " AND (a.student_name LIKE ? OR s.student_id LIKE ?)"
                q = f"%{query.strip()}%"
                params.extend([q, q])
            sql += " ORDER BY sess.session_date DESC, a.id DESC"
            return [dict(r) for r in conn.execute(sql, params).fetchall()]

    def student_stats(self, student_pk: int) -> Dict[str, Any]:
        records = self.list_attendance(student_pk=student_pk)
        total = len(records)
        present = sum(1 for r in records if r["status"] == "Present")
        absent = sum(1 for r in records if r["status"] == "Absent")
        late = sum(1 for r in records if r["status"] == "Late")
        excused = sum(1 for r in records if r["status"] == "Excused")
        rate = round((present + late) / total * 100, 1) if total else 0.0
        return {
            "total": total,
            "present": present,
            "absent": absent,
            "late": late,
            "excused": excused,
            "rate": rate,
            "records": records,
        }

    def delete_all_attendance(self, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM attendance")
            conn.execute("DELETE FROM sessions")
        if actor:
            self.log_audit(actor, "delete_all_attendance", "attendance", "", "")


    def monthly_attendance_matrix(
        self,
        year: int,
        month: int,
        class_id: Optional[int] = None,
        student_pk: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Rows of {date, student_id, student_name, status, class_name} for a month."""
        start = f"{year:04d}-{month:02d}-01"
        if month == 12:
            end = f"{year+1:04d}-01-01"
        else:
            end = f"{year:04d}-{month+1:02d}-01"
        q = """
            SELECT s.session_date, st.student_id AS student_code, st.name AS student_name,
                   a.status, c.name AS class_name, a.student_id AS student_pk
            FROM attendance a
            LEFT JOIN sessions s ON s.id = a.session_id
            LEFT JOIN students st ON st.id = a.student_id
            LEFT JOIN classes c ON c.id = s.class_id
            WHERE s.session_date >= ? AND s.session_date < ?
        """
        params: list = [start, end]
        if class_id:
            q += " AND s.class_id = ?"
            params.append(class_id)
        if student_pk:
            q += " AND a.student_id = ?"
            params.append(student_pk)
        q += " ORDER BY s.session_date, st.name"
        with self.connection() as conn:
            rows = conn.execute(q, params).fetchall()
            return [dict(r) for r in rows]

    def status_counts_last_days(self, days: int = 14) -> List[Dict[str, Any]]:
        """Daily present/absent/late counts for chart."""
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT s.session_date AS d,
                       SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) AS present,
                       SUM(CASE WHEN a.status='Absent' THEN 1 ELSE 0 END) AS absent,
                       SUM(CASE WHEN a.status='Late' THEN 1 ELSE 0 END) AS late
                FROM attendance a
                JOIN sessions s ON s.id = a.session_id
                WHERE s.session_date >= date('now', ?)
                GROUP BY s.session_date
                ORDER BY s.session_date
                """,
                (f"-{int(days)} days",),
            ).fetchall()
            return [dict(r) for r in rows]

    def professor_workload(self) -> List[Dict[str, Any]]:
        """For admin: each professor, assigned classes and total students."""
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT u.username, u.full_name, u.role,
                       COUNT(DISTINCT tc.class_id) AS class_count,
                       COUNT(DISTINCT st.id) AS student_count
                FROM users u
                LEFT JOIN teacher_classes tc ON tc.username = u.username
                LEFT JOIN students st ON st.class_id = tc.class_id
                WHERE u.role IN ('professor', 'assistant', 'head')
                GROUP BY u.username
                ORDER BY u.full_name
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def dashboard_stats(self) -> Dict[str, int]:
        today = datetime.now().strftime("%Y-%m-%d")
        with self.connection() as conn:
            students = conn.execute("SELECT COUNT(*) AS c FROM students").fetchone()["c"]
            classes = conn.execute("SELECT COUNT(*) AS c FROM classes").fetchone()["c"]
            records = conn.execute("SELECT COUNT(*) AS c FROM attendance").fetchone()["c"]
            sessions = conn.execute("SELECT COUNT(*) AS c FROM sessions").fetchone()["c"]
            today_present = conn.execute(
                """
                SELECT COUNT(*) AS c FROM attendance a
                JOIN sessions s ON s.id = a.session_id
                WHERE s.session_date=? AND a.status='Present'
                """,
                (today,),
            ).fetchone()["c"]
            today_absent = conn.execute(
                """
                SELECT COUNT(*) AS c FROM attendance a
                JOIN sessions s ON s.id = a.session_id
                WHERE s.session_date=? AND a.status='Absent'
                """,
                (today,),
            ).fetchone()["c"]
            today_late = conn.execute(
                """
                SELECT COUNT(*) AS c FROM attendance a
                JOIN sessions s ON s.id = a.session_id
                WHERE s.session_date=? AND a.status='Late'
                """,
                (today,),
            ).fetchone()["c"]
            return {
                "students": students,
                "classes": classes,
                "records": records,
                "sessions": sessions,
                "today_present": today_present,
                "today_absent": today_absent,
                "today_late": today_late,
            }

    def backup_db(self, actor: str = "") -> Path:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = BACKUP_DIR / f"attendance_backup_{stamp}.db"
        shutil.copy2(self.db_path, dest)
        if actor:
            self.log_audit(actor, "backup", "database", "", str(dest))
        return dest


    def export_json_bundle(self) -> Dict[str, Any]:
        """Full portable snapshot for desktop <-> web sync."""
        with self.connection() as conn:
            def all_rows(table: str):
                try:
                    return [dict(r) for r in conn.execute(f"SELECT * FROM {table}").fetchall()]
                except Exception:
                    return []

            users_public = []
            for u in all_rows("users"):
                users_public.append(
                    {
                        "username": u.get("username"),
                        "full_name": u.get("full_name"),
                        "role": u.get("role"),
                        "department_id": u.get("department_id"),
                    }
                )
            return {
                "format": "ams-sync-v1",
                "version": "7.1",
                "exported_at": datetime.now().isoformat(timespec="seconds"),
                "departments": all_rows("departments"),
                "classes": all_rows("classes"),
                "students": all_rows("students"),
                "sessions": all_rows("sessions"),
                "attendance": all_rows("attendance"),
                "teacher_classes": all_rows("teacher_classes"),
                "users_public": users_public,
            }

    def import_json_bundle(self, data: Dict[str, Any], actor: str = "", merge: bool = True) -> str:
        """Import sync bundle. merge=True keeps existing rows when possible."""
        if not isinstance(data, dict) or data.get("format") not in ("ams-sync-v1", "ams-web-v1"):
            raise ValueError("Invalid sync file format")
        with self.connection() as conn:
            if not merge:
                for table in (
                    "attendance",
                    "sessions",
                    "students",
                    "teacher_classes",
                    "classes",
                    "departments",
                ):
                    try:
                        conn.execute(f"DELETE FROM {table}")
                    except Exception:
                        pass

            for d in data.get("departments") or []:
                try:
                    conn.execute(
                        "INSERT OR IGNORE INTO departments (id, name, code) VALUES (?, ?, ?)",
                        (d.get("id"), d.get("name"), d.get("code")),
                    )
                except Exception:
                    try:
                        conn.execute(
                            "INSERT OR IGNORE INTO departments (name, code) VALUES (?, ?)",
                            (d.get("name"), d.get("code")),
                        )
                    except Exception:
                        pass

            for c in data.get("classes") or []:
                try:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO classes (id, code, name, description, department_id)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            c.get("id"),
                            c.get("code"),
                            c.get("name"),
                            c.get("description"),
                            c.get("department_id"),
                        ),
                    )
                except Exception:
                    pass

            for s in data.get("students") or []:
                sid = s.get("student_id") or s.get("studentId")
                cid = s.get("class_id") or s.get("classId")
                try:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO students (id, student_id, name, class_id, notes)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (s.get("id"), sid, s.get("name"), cid, s.get("notes") or ""),
                    )
                except Exception:
                    try:
                        conn.execute(
                            "INSERT OR IGNORE INTO students (student_id, name, class_id) VALUES (?, ?, ?)",
                            (sid, s.get("name"), cid),
                        )
                    except Exception:
                        pass

            for tc in data.get("teacher_classes") or []:
                try:
                    conn.execute(
                        "INSERT OR IGNORE INTO teacher_classes (username, class_id) VALUES (?, ?)",
                        (tc.get("username"), tc.get("class_id") or tc.get("classId")),
                    )
                except Exception:
                    pass

            for sess in data.get("sessions") or []:
                try:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO sessions (id, class_id, session_date, title, created_by)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            sess.get("id"),
                            sess.get("class_id"),
                            sess.get("session_date"),
                            sess.get("title"),
                            sess.get("created_by"),
                        ),
                    )
                except Exception:
                    pass

            for a in data.get("attendance") or data.get("records") or []:
                try:
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO attendance
                            (id, session_id, student_id, student_name, status, marked_by, notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            a.get("id"),
                            a.get("session_id"),
                            a.get("student_id") or a.get("student_pk"),
                            a.get("student_name") or a.get("name"),
                            a.get("status"),
                            a.get("marked_by") or a.get("by"),
                            a.get("notes") or "",
                        ),
                    )
                except Exception:
                    try:
                        conn.execute(
                            """
                            INSERT INTO attendance (student_name, status, marked_by, notes)
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                a.get("student_name") or a.get("name"),
                                a.get("status"),
                                a.get("marked_by") or a.get("by"),
                                a.get("notes") or "",
                            ),
                        )
                    except Exception:
                        pass

        if actor:
            self.log_audit(actor, "import_json", "sync", "", str(data.get("exported_at", "")))
        return "ok"



    def add_term(self, name: str, start_date: str = "", end_date: str = "", is_current: bool = False, actor: str = "") -> int:
        with self.connection() as conn:
            if is_current:
                conn.execute("UPDATE academic_terms SET is_current=0")
            cur = conn.execute(
                "INSERT INTO academic_terms (name, start_date, end_date, is_current) VALUES (?, ?, ?, ?)",
                (name.strip(), start_date, end_date, 1 if is_current else 0),
            )
            tid = cur.lastrowid
        if actor:
            self.log_audit(actor, "create_term", "term", str(tid), name)
        return tid

    def list_terms(self) -> list:
        with self.connection() as conn:
            try:
                rows = conn.execute("SELECT * FROM academic_terms ORDER BY id DESC").fetchall()
                return [dict(r) for r in rows]
            except Exception:
                return []

    def set_current_term(self, term_id: int, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute("UPDATE academic_terms SET is_current=0")
            conn.execute("UPDATE academic_terms SET is_current=1 WHERE id=?", (term_id,))
        if actor:
            self.log_audit(actor, "set_current_term", "term", str(term_id))

    def delete_term(self, term_id: int, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute("DELETE FROM academic_terms WHERE id=?", (term_id,))
        if actor:
            self.log_audit(actor, "delete_term", "term", str(term_id))

    def add_leave(self, student_pk, student_name, start_date, end_date, reason, created_by="") -> int:
        with self.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO leave_requests
                    (student_id, student_name, start_date, end_date, reason, status, created_by)
                VALUES (?, ?, ?, ?, ?, 'Pending', ?)
                """,
                (student_pk, student_name, start_date, end_date, reason, created_by),
            )
            return cur.lastrowid

    def list_leaves(self, status: str = "") -> list:
        with self.connection() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM leave_requests WHERE status=? ORDER BY id DESC", (status,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM leave_requests ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

    def set_leave_status(self, leave_id: int, status: str, actor: str = "") -> None:
        with self.connection() as conn:
            conn.execute("UPDATE leave_requests SET status=? WHERE id=?", (status, leave_id))
        if actor:
            self.log_audit(actor, "leave_"+status.lower(), "leave", str(leave_id))

    def today_alerts(self) -> dict:
        today = datetime.now().strftime("%Y-%m-%d")
        absent = late = pending = 0
        try:
            with self.connection() as conn:
                absent = conn.execute(
                    """
                    SELECT COUNT(*) AS c FROM attendance a
                    JOIN sessions s ON s.id = a.session_id
                    WHERE s.session_date=? AND a.status='Absent'
                    """,
                    (today,),
                ).fetchone()["c"]
                late = conn.execute(
                    """
                    SELECT COUNT(*) AS c FROM attendance a
                    JOIN sessions s ON s.id = a.session_id
                    WHERE s.session_date=? AND a.status='Late'
                    """,
                    (today,),
                ).fetchone()["c"]
                try:
                    pending = conn.execute(
                        "SELECT COUNT(*) AS c FROM leave_requests WHERE status='Pending'"
                    ).fetchone()["c"]
                except Exception:
                    pending = 0
        except Exception:
            pass
        return {"absent_today": absent, "late_today": late, "pending_leaves": pending}

    def wipe_all_data(self, actor: str = "", keep_admin: bool = True) -> None:
        """Erase business data. Optionally keep admin users for a fresh deploy."""
        with self.connection() as conn:
            conn.execute("DELETE FROM attendance")
            conn.execute("DELETE FROM sessions")
            conn.execute("DELETE FROM students")
            conn.execute("DELETE FROM classes")
            conn.execute("DELETE FROM audit_log")
            if not keep_admin:
                conn.execute("DELETE FROM users")
            else:
                conn.execute("DELETE FROM users WHERE role != 'admin'")
        if actor:
            self.log_audit(actor, "wipe_all_data", "system", "", f"keep_admin={keep_admin}")

    def restore_db(self, backup_path: str, actor: str = "") -> None:

        src = Path(backup_path)
        if not src.exists():
            raise FileNotFoundError(backup_path)
        shutil.copy2(src, self.db_path)
        if actor:
            self.log_audit(actor, "restore", "database", "", str(src))

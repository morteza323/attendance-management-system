"""
Main application shell with tabbed interface:
Dashboard | Students | Classes | Attendance | History | Settings | (Users for admin)
"""

from __future__ import annotations

from pathlib import Path

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog
from typing import Any, Dict, List, Optional

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from app.database import Database
from app.services.export_service import ExportService
from app.utils.config import (
    ALL_ROLES,
    APP_VERSION,
    ATTENDANCE_STATUSES,
    DEFAULT_SETTINGS,
    PERM,
    ROLE_PERMISSIONS,
    SUPPORTED_LANGUAGES,
    SUPPORTED_THEMES,
)
from app.utils.i18n import Translator
from app.utils.subjects import suggest_subjects, localize_subject
from app.utils.departments_dict import suggest_departments, localize_department
from app.utils.names_dict import suggest_first_names, localize_first_name, compose_full_name, split_full_name
from app.utils.autocomplete import bind_autocomplete
from app.utils.placeholders import add_placeholder, entry_value
from app.utils.term_codes import default_term_code, term_code_label
from app.database import generate_code


class MainApp:
    def __init__(self, user: Dict[str, Any], db: Database):
        self.user = user
        self.db = db
        self.export_svc = ExportService()
        self.perms = ROLE_PERMISSIONS.get(user["role"], set())

        stored = db.load_settings()
        self.settings = {**DEFAULT_SETTINGS, **stored}
        # Per-user language (guest falls back to login_language)
        if user.get("role") != "guest" and user.get("username"):
            user_lang = user.get("preferred_language") or db.get_user_language(user["username"])
            user_theme = user.get("preferred_theme") or db.get_user_theme(user["username"])
        else:
            user_lang = self.settings.get("login_language") or self.settings.get("language", "English")
            user_theme = self.settings.get("theme", "cosmo")
        self.settings["language"] = user_lang or "English"
        self.settings["theme"] = user_theme or "cosmo"
        self.t = Translator(self.settings.get("language", "English"))

        theme = self.settings.get("theme", "cosmo")
        if theme not in SUPPORTED_THEMES:
            theme = "cosmo"

        self.root = ttk.Window(themename=theme)
        self._set_app_icon()
        self.root.title(f"{self.t('app_title')} v{APP_VERSION} — {user['full_name']} ({user['role']})")
        self.root.geometry("1100x720")
        self.root.minsize(960, 600)
        self._apply_rtl()

        self._build()
        try:
            self._animate_startup()
        except Exception:
            pass
        try:
            self._start_auto_refresh()
        except Exception:
            pass
        try:
            self._start_auto_sync()
        except Exception:
            pass
        try:
            self._bind_shortcuts()
        except Exception:
            pass
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ──────────────────────────────────────────────────────────────
    def _has(self, perm: str) -> bool:
        return perm in self.perms

    def _style_tree(self, tree, columns, widths=None):
        """Center headers and cell text."""
        widths = widths or {}
        for c in columns:
            tree.heading(c, text=c if isinstance(c, str) else c, anchor=CENTER)
            tree.column(c, anchor=CENTER, width=widths.get(c, 110))

    def _enable_tree_sort(self, tree, columns, labels=None):
        """Click column header to sort ascending/descending."""
        labels = labels or {c: c for c in columns}
        state = getattr(tree, "_sort_state", {"col": None, "asc": True})
        tree._sort_state = state

        def sort_by(col):
            items = [(tree.set(k, col), k) for k in tree.get_children("")]
            # numeric if possible
            def key(item):
                v = item[0]
                try:
                    return (0, float(v))
                except Exception:
                    return (1, (v or "").lower())

            if state["col"] == col:
                state["asc"] = not state["asc"]
            else:
                state["col"] = col
                state["asc"] = True
            items.sort(key=key, reverse=not state["asc"])
            for idx, (_, k) in enumerate(items):
                tree.move(k, "", idx)
            # update headings indicator
            for c in columns:
                base = labels.get(c, c)
                if c == col:
                    tree.heading(c, text=f"{base} {'▲' if state['asc'] else '▼'}", command=lambda cc=c: sort_by(cc))
                else:
                    tree.heading(c, text=base, command=lambda cc=c: sort_by(cc))

        for c in columns:
            tree.heading(c, text=labels.get(c, c), command=lambda cc=c: sort_by(cc))

    def _allowed_class_ids(self):
        """None = all classes (admin). Head = department classes. Professor = assigned."""
        role = self.user.get("role")
        if role == "admin":
            return None
        if role == "head":
            dept = self.user.get("department_id")
            if not dept:
                return []
            return [c["id"] for c in self.db.list_classes() if c.get("department_id") == dept]
        if role in ("professor", "assistant"):
            return self.db.list_teacher_class_ids(self.user["username"])
        if role == "viewer":
            return None  # can view all history via list; no mark
        return []

    def _build(self) -> None:
        # Top bar
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill=X)
        ttk.Label(
            top,
            text=f"{self.t('welcome')}, {self.user['full_name']}",
            font=("Segoe UI", 12, "bold"),
        ).pack(side=LEFT)
        if self.user["role"] == "guest":
            ttk.Label(top, text=self.t("guest_notice"), bootstyle="warning").pack(side=LEFT, padx=12)
        ttk.Button(top, text=self.t("logout"), bootstyle="secondary-outline", command=self._logout).pack(side=RIGHT)

        self.nb = ttk.Notebook(self.root, bootstyle="primary")
        self.nb.pack(fill=BOTH, expand=YES, padx=8, pady=4)

        role = self.user.get("role")

        def _safe(name, fn):
            try:
                fn()
            except Exception as exc:
                # Keep other tabs alive if one panel fails
                try:
                    import traceback
                    traceback.print_exc()
                except Exception:
                    pass
                try:
                    frame = ttk.Frame(self.nb, padding=12)
                    self.nb.add(frame, text=f"  {name}  ")
                    ttk.Label(
                        frame,
                        text=f"This tab failed to load:\n{exc}",
                        bootstyle="danger",
                        wraplength=700,
                    ).pack(anchor=W, pady=12)
                except Exception:
                    pass

        if role == "student":
            _safe("Student", self._tab_student_portal)
        elif role == "guest":
            _safe("Dashboard", self._tab_dashboard)
            _safe("Students", self._tab_students_guest)
        else:
            _safe("Dashboard", self._tab_dashboard)
            if self._has(PERM["manage_students"]):
                _safe("Students", self._tab_students)
            if self._has(PERM["manage_classes"]):
                _safe("Classes", self._tab_classes)
            if self._has(PERM["take_attendance"]):
                _safe("Attendance", self._tab_attendance)
            if self._has(PERM["view_all_history"]) or self._has(PERM["view_own_history"]):
                _safe("History", self._tab_history)
                _safe("Calendar", self._tab_calendar)
            if role in ("admin", "head", "professor"):
                _safe("Leaves", self._tab_leaves)
            if self._has(PERM["change_settings"]):
                _safe("Settings", self._tab_settings)
            if self._has(PERM["manage_users"]):
                _safe("Users", self._tab_users)
                _safe("Departments", self._tab_departments)
                _safe("Terms", self._tab_terms)
            elif role == "head":
                _safe("Users", self._tab_users_head)
            if self._has(PERM["view_audit"]):
                _safe("Audit", self._tab_audit)

    # ═══════════════════════ DASHBOARD ═══════════════════════════
    def _tab_student_portal(self) -> None:
        """Student sees only their own attendance, grouped by date."""
        frame = ttk.Frame(self.nb, padding=16)
        self.nb.add(frame, text=f"  {self.t('history')}  ")
        ttk.Label(
            frame,
            text=f"{self.user.get('full_name')}  ({self.user.get('student_id')})",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor=W, pady=(0, 8))

        pk = self.user.get("student_pk")
        records = self.db.list_attendance(student_pk=pk) if pk else []
        # group by date
        by_date = {}
        for r in records:
            d = r.get("session_date") or "?"
            by_date.setdefault(d, []).append(r)

        if not by_date:
            ttk.Label(frame, text=self.t("no_records")).pack(anchor=W)
            return

        canvas = tk.Canvas(frame, highlightthickness=0)
        scroll = ttk.Scrollbar(frame, orient=VERTICAL, command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=LEFT, fill=BOTH, expand=YES)
        scroll.pack(side=RIGHT, fill=Y)

        lang = self.settings.get("language", "English")
        for date in sorted(by_date.keys(), reverse=True):
            box = ttk.Labelframe(inner, text=date, padding=8)
            box.pack(fill=X, pady=6, padx=4)
            for r in by_date[date]:
                cname = localize_subject(r.get("class_name") or "—", lang)
                status = r.get("status") or ""
                ttk.Label(box, text=f"  {cname}  →  {status}").pack(anchor=W)

    def _tab_departments(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text="  Departments  ")
        bar = ttk.Frame(frame)
        bar.pack(fill=X)
        ttk.Button(bar, text="Add Department", bootstyle=SUCCESS, command=self._add_department_dialog).pack(side=LEFT, padx=6)
        ttk.Button(bar, text="Import…", bootstyle="info-outline", command=self._import_departments).pack(side=LEFT, padx=6)
        cols = ("id", "name", "code")
        self.dept_tree = ttk.Treeview(frame, columns=cols, show="headings", height=12)
        for c in cols:
            self.dept_tree.heading(c, text=c, anchor=CENTER)
            self.dept_tree.column(c, width=140, anchor=CENTER)
        self._enable_tree_sort(self.dept_tree, cols, {c: c for c in cols})
        self.dept_tree.pack(fill=BOTH, expand=YES, pady=8)
        ttk.Button(frame, text=self.t("delete"), bootstyle="danger-outline", command=self._del_dept).pack(anchor=W)
        self._refresh_depts()

    def _refresh_depts(self) -> None:
        for i in self.dept_tree.get_children():
            self.dept_tree.delete(i)
        lang = self.settings.get("language", "English")
        for d in self.db.list_departments():
            self.dept_tree.insert(
                "", END,
                values=(d["id"], localize_department(d["name"], lang), d.get("code") or ""),
            )


    def _add_department_dialog(self) -> None:
        dlg = ttk.Toplevel(self.root)
        dlg.title("Add Department")
        dlg.geometry("480x360")
        dlg.minsize(440, 320)
        dlg.transient(self.root)
        dlg.grab_set()
        btn_bar = ttk.Frame(dlg, padding=(12, 8))
        btn_bar.pack(side=BOTTOM, fill=X)
        f = ttk.Frame(dlg, padding=16)
        f.pack(fill=BOTH, expand=YES)
        lang = self.settings.get("language", "English")
        ttk.Label(f, text="Department name").pack(anchor=W)
        name_var = tk.StringVar()
        entry = ttk.Entry(f, textvariable=name_var)
        entry.pack(fill=X, pady=4)
        add_placeholder(entry, "Type department name here…")
        suggest = tk.Listbox(f, height=6)
        suggest.pack_forget()
        bind_autocomplete(
            entry,
            suggest,
            lambda q: suggest_departments(q, lang),
            on_accept=lambda v: name_var.set(v),
        )
        ttk.Label(f, text="Code (optional)").pack(anchor=W, pady=(8, 0))
        code_var = tk.StringVar()
        ttk.Entry(f, textvariable=code_var).pack(fill=X, pady=4)

        def save():
            name = entry_value(entry) or name_var.get().strip()
            if not name or name.startswith("Type "):
                messagebox.showerror(self.t("error"), self.t("fields_required"))
                return
            try:
                self.db.add_department(name, code=code_var.get().strip(), actor=self.user["username"])
                dlg.destroy()
                self._refresh_depts()
            except Exception as e:
                messagebox.showerror(self.t("error"), str(e))

        ttk.Button(btn_bar, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(side=RIGHT, padx=4)
        ttk.Button(btn_bar, text="Cancel", bootstyle="secondary-outline", command=dlg.destroy).pack(side=RIGHT, padx=4)
        entry.focus_set()

    def _add_dept(self) -> None:
        name = self.dept_name.get().strip()
        if not name:
            return
        try:
            self.db.add_department(name, actor=self.user["username"])
            self.dept_name.set("")
            self._refresh_depts()
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))


    def _import_departments(self) -> None:
        from tkinter import filedialog
        dlg = ttk.Toplevel(self.root)
        dlg.title("Import Departments")
        dlg.geometry("520x420")
        dlg.minsize(480, 380)
        dlg.transient(self.root)
        dlg.grab_set()
        f = ttk.Frame(dlg, padding=12)
        f.pack(fill=BOTH, expand=YES)
        ttk.Label(f, text="One department name per line (or load .txt / .csv)").pack(anchor=W)
        txt = tk.Text(f, height=14)
        txt.pack(fill=BOTH, expand=YES, pady=6)

        def load_file():
            path = filedialog.askopenfilename(filetypes=[("Text/CSV", "*.txt *.csv"), ("All", "*.*")])
            if not path:
                return
            try:
                content = Path(path).read_text(encoding="utf-8")
                txt.delete("1.0", END)
                txt.insert("1.0", content)
            except Exception as e:
                messagebox.showerror(self.t("error"), str(e))

        def do_import():
            n = 0
            for line in txt.get("1.0", END).splitlines():
                name = line.strip().split(",")[0].strip()
                if not name:
                    continue
                try:
                    self.db.add_department(name, actor=self.user["username"])
                    n += 1
                except Exception:
                    pass
            messagebox.showinfo(self.t("success"), f"Imported: {n}")
            dlg.destroy()
            self._refresh_depts()

        btn = ttk.Frame(f)
        btn.pack(fill=X, pady=6)
        ttk.Button(btn, text="Load file…", bootstyle="info-outline", command=load_file).pack(side=LEFT, padx=4)
        ttk.Button(btn, text=self.t("save"), bootstyle=SUCCESS, command=do_import).pack(side=LEFT, padx=4)

    def _del_dept(self) -> None:
        sel = self.dept_tree.selection()
        if not sel:
            return
        did = int(self.dept_tree.item(sel[0])["values"][0])
        if messagebox.askyesno(self.t("warning"), "Delete department?"):
            self.db.delete_department(did, actor=self.user["username"])
            self._refresh_depts()

    def _tab_dashboard(self) -> None:
        frame = ttk.Frame(self.nb, padding=16)
        self.nb.add(frame, text=f"  {self.t('dashboard')}  ")

        self._dash_cards = ttk.Frame(frame)
        self._dash_cards.pack(fill=X, pady=8)
        self._render_dashboard_cards()

        self.alert_label = ttk.Label(frame, text="", bootstyle="warning", font=("Segoe UI", 10))
        self.alert_label.pack(pady=6)
        try:
            self._update_alerts()
        except Exception:
            pass

        # Charts row
        charts = ttk.Frame(frame)
        charts.pack(fill=BOTH, expand=YES, pady=8)
        left = ttk.Labelframe(charts, text="Last 14 days", padding=8)
        left.pack(side=LEFT, fill=BOTH, expand=YES, padx=(0, 6))
        self._chart_canvas = tk.Canvas(left, height=180, highlightthickness=0)
        self._chart_canvas.pack(fill=BOTH, expand=YES)
        self._draw_status_chart()

        if self.user.get("role") == "admin":
            right = ttk.Labelframe(charts, text="Professors · classes · students", padding=8)
            right.pack(side=LEFT, fill=BOTH, expand=YES, padx=(6, 0))
            cols = ("name", "classes", "students")
            self._workload_tree = ttk.Treeview(right, columns=cols, show="headings", height=7, bootstyle="info")
            for c, h in zip(cols, ["Professor", "Classes", "Students"]):
                self._workload_tree.heading(c, text=h, anchor=CENTER)
                self._workload_tree.column(c, width=100, anchor=CENTER)
            self._workload_tree.pack(fill=BOTH, expand=YES)
            self._refresh_workload()

        ttk.Label(frame, text=self.t("about_text"), bootstyle="secondary").pack(pady=8)
        ttk.Label(frame, text="Shortcuts: Ctrl+K search · Ctrl+R / F5 refresh", bootstyle="secondary").pack()
        ttk.Button(frame, text=self.t("refresh"), command=self._global_refresh).pack(pady=6)

    def _render_dashboard_cards(self) -> None:
        for w in self._dash_cards.winfo_children():
            w.destroy()
        stats = self.db.dashboard_stats()
        items = [
            (self.t("students"), "students"),
            (self.t("classes"), "classes"),
            (self.t("history"), "records"),
            ("Sessions", "sessions"),
            (self.t("today_present"), "today_present"),
            (self.t("today_absent"), "today_absent"),
            (self.t("today_late"), "today_late"),
        ]
        self._dash_card_labels = []
        for label, key in items:
            card = ttk.Labelframe(self._dash_cards, text=label, padding=12)
            card.pack(side=LEFT, expand=YES, fill=X, padx=4)
            val = ttk.Label(card, text=str(stats.get(key, 0)), font=("Segoe UI", 18, "bold"))
            val.pack()
            self._dash_card_labels.append(val)
        # subtle number pulse animation
        self._animate_cards()

    def _animate_cards(self) -> None:
        labels = getattr(self, "_dash_card_labels", [])
        if not labels:
            return
        sizes = [16, 17, 18, 19, 18, 17]
        state = {"i": 0, "steps": 0}

        def step():
            if state["steps"] > 12:
                for lb in labels:
                    try:
                        lb.configure(font=("Segoe UI", 18, "bold"))
                    except Exception:
                        pass
                return
            sz = sizes[state["i"] % len(sizes)]
            for lb in labels:
                try:
                    lb.configure(font=("Segoe UI", sz, "bold"))
                except Exception:
                    pass
            state["i"] += 1
            state["steps"] += 1
            self.root.after(40, step)

        self.root.after(80, step)

    def _draw_status_chart(self) -> None:
        if not hasattr(self, "_chart_canvas"):
            return
        c = self._chart_canvas
        c.delete("all")
        try:
            data = self.db.status_counts_last_days(14)
        except Exception:
            data = []
        w = max(c.winfo_width(), 320)
        h = max(c.winfo_height(), 160)
        if w < 50:
            w = 400
        if not data:
            c.create_text(w // 2, h // 2, text="No attendance data yet", fill="#94a3b8")
            return
        max_v = max(
            max(int(r.get("present") or 0), int(r.get("absent") or 0), int(r.get("late") or 0))
            for r in data
        ) or 1
        n = len(data)
        gap = 8
        group_w = max(12, (w - 40) / max(n, 1))
        bar_w = max(3, (group_w - gap) / 3)
        colors = {"present": "#22c55e", "absent": "#ef4444", "late": "#f59e0b"}
        for i, r in enumerate(data):
            x0 = 20 + i * group_w
            for j, key in enumerate(("present", "absent", "late")):
                val = int(r.get(key) or 0)
                bh = (val / max_v) * (h - 40)
                x = x0 + j * bar_w
                c.create_rectangle(x, h - 20 - bh, x + bar_w - 1, h - 20, fill=colors[key], width=0)
        # legend
        c.create_rectangle(20, 8, 32, 20, fill="#22c55e", width=0)
        c.create_text(36, 14, text="Present", anchor=W, fill="#64748b", font=("Segoe UI", 8))
        c.create_rectangle(100, 8, 112, 20, fill="#ef4444", width=0)
        c.create_text(116, 14, text="Absent", anchor=W, fill="#64748b", font=("Segoe UI", 8))
        c.create_rectangle(180, 8, 192, 20, fill="#f59e0b", width=0)
        c.create_text(196, 14, text="Late", anchor=W, fill="#64748b", font=("Segoe UI", 8))

    def _refresh_workload(self) -> None:
        if not hasattr(self, "_workload_tree"):
            return
        for i in self._workload_tree.get_children():
            self._workload_tree.delete(i)
        try:
            rows = self.db.professor_workload()
        except Exception:
            rows = []
        for r in rows:
            self._workload_tree.insert(
                "", END,
                values=(r.get("full_name") or r.get("username"), r.get("class_count", 0), r.get("student_count", 0)),
            )

    # ═══════════════════════ STUDENTS ════════════════════════════
    def _tab_students_guest(self) -> None:
        """Guest: only class sizes + censored names/IDs. No attendance actions."""
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('students')}  ")
        ttk.Label(
            frame,
            text=self.t("guest_notice"),
            bootstyle="warning",
            wraplength=700,
        ).pack(anchor=W, pady=(0, 10))

        # Class counts
        cls_frame = ttk.Labelframe(frame, text=self.t("classes"), padding=10)
        cls_frame.pack(fill=X, pady=6)
        for c in self.db.list_classes():
            disp = localize_subject(c["name"], self.settings.get("language", "English"))
            ttk.Label(
                cls_frame,
                text=f"{disp}  —  {self.t('students')}: {c['student_count']}",
            ).pack(anchor=W, pady=2)

        cols = ("class_name", "student_id", "name")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=14, bootstyle="secondary")
        tree.heading("class_name", text=self.t("class_group"), anchor=CENTER)
        tree.heading("student_id", text=self.t("student_id"), anchor=CENTER)
        tree.heading("name", text=self.t("student_name"), anchor=CENTER)
        for c in cols:
            tree.column(c, width=160, anchor=CENTER)
        tree.pack(fill=BOTH, expand=YES, pady=8)

        def censor_id(sid: str) -> str:
            s = str(sid or "")
            if len(s) <= 2:
                return "**"
            return s[:1] + "***" + s[-1:]

        def censor_name(name: str) -> str:
            n = (name or "").strip()
            if not n:
                return "***"
            parts = n.split()
            out = []
            for p in parts:
                out.append(p[:2] + "***" if len(p) > 2 else p[0] + "***")
            return " ".join(out)

        for r in self.db.list_students():
            tree.insert(
                "",
                END,
                values=(
                    r.get("class_name") or "—",
                    censor_id(r.get("student_id")),
                    censor_name(r.get("name")),
                ),
            )

    def _tab_students(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('students')}  ")
        self._students_frame = frame

        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=X, pady=(0, 8))

        self.stu_search = tk.StringVar()
        ttk.Entry(toolbar, textvariable=self.stu_search, width=28).pack(side=LEFT)
        ttk.Button(toolbar, text=self.t("search"), command=self._refresh_students).pack(side=LEFT, padx=4)

        self.stu_class_filter = tk.StringVar(value=self.t("all"))
        self.stu_class_combo = ttk.Combobox(toolbar, textvariable=self.stu_class_filter, width=18, state="readonly")
        self.stu_class_combo.pack(side=LEFT, padx=8)
        self.stu_class_combo.bind("<<ComboboxSelected>>", lambda e: self._refresh_students())

        if self._has(PERM["manage_students"]):
            ttk.Button(toolbar, text=self.t("add_student"), bootstyle=SUCCESS, command=self._add_student_dialog).pack(side=RIGHT, padx=2)
            ttk.Button(toolbar, text=self.t("import_students"), bootstyle="info-outline", command=self._import_students).pack(side=RIGHT, padx=2)
            ttk.Button(toolbar, text="Excel Batch", bootstyle="info", command=self._import_batch_excel).pack(side=RIGHT, padx=2)

        cols = ("id", "student_id", "name", "class_name")
        self.stu_tree = ttk.Treeview(frame, columns=cols, show="headings", height=16, bootstyle="info")
        headings = {"id": "PK", "student_id": self.t("student_id"), "name": self.t("student_name"), "class_name": self.t("class_group")}
        for c in cols:
            self.stu_tree.heading(c, text=headings[c], anchor=CENTER)
            self.stu_tree.column(c, width=120 if c != "name" else 180, anchor=CENTER)
        self.stu_tree.column("id", width=50, anchor=CENTER)
        self._enable_tree_sort(self.stu_tree, cols, headings)
        sb = ttk.Scrollbar(frame, orient=VERTICAL, command=self.stu_tree.yview)
        self.stu_tree.configure(yscrollcommand=sb.set)
        self.stu_tree.pack(side=LEFT, fill=BOTH, expand=YES)
        sb.pack(side=RIGHT, fill=Y)

        act = ttk.Frame(frame)
        act.pack(fill=X, pady=6)
        ttk.Button(act, text=self.t("student_profile"), bootstyle=PRIMARY, command=self._student_profile).pack(side=LEFT, padx=2)
        if self._has(PERM["manage_students"]):
            ttk.Button(act, text=self.t("edit"), command=self._edit_student).pack(side=LEFT, padx=2)
            ttk.Button(act, text=self.t("delete"), bootstyle="danger-outline", command=self._delete_student).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("refresh"), command=self._refresh_students).pack(side=RIGHT)

        self._refresh_students()

    def _class_choices(self) -> List[str]:
        classes = self.db.list_classes()
        allowed = self._allowed_class_ids()
        lang = self.settings.get("language", "English")
        items = []
        for c in classes:
            if allowed is not None and c["id"] not in allowed:
                continue
            items.append(f"{c['id']}: {localize_subject(c['name'], lang)}")
        return [self.t("all")] + items

    def _parse_class_filter(self) -> Optional[int]:
        val = self.stu_class_filter.get()
        if not val or val == self.t("all"):
            return None
        try:
            return int(val.split(":")[0])
        except Exception:
            return None

    def _refresh_students(self) -> None:
        self.stu_class_combo["values"] = self._class_choices()
        for i in self.stu_tree.get_children():
            self.stu_tree.delete(i)
        allowed = self._allowed_class_ids()
        class_filter = self._parse_class_filter()
        if allowed is not None:
            if class_filter and class_filter not in allowed:
                rows = []
            elif class_filter:
                rows = self.db.list_students(class_id=class_filter, query=self.stu_search.get())
            else:
                rows = []
                for cid in allowed:
                    rows.extend(self.db.list_students(class_id=cid, query=self.stu_search.get()))
        else:
            rows = self.db.list_students(class_id=class_filter, query=self.stu_search.get())
        for r in rows:
            cname = localize_subject(r.get("class_name") or "", self.settings.get("language", "English"))
            self.stu_tree.insert("", END, values=(r["id"], r["student_id"], r["name"], cname))

    def _selected_student_pk(self) -> Optional[int]:
        sel = self.stu_tree.selection()
        if not sel:
            return None
        return int(self.stu_tree.item(sel[0])["values"][0])

    def _add_student_dialog(self) -> None:
        self._student_form_dialog()

    def _edit_student(self) -> None:
        pk = self._selected_student_pk()
        if not pk:
            return
        stu = self.db.get_student(pk)
        if stu:
            self._student_form_dialog(stu)

    def _student_form_dialog(self, existing: Optional[Dict] = None) -> None:
        dlg = ttk.Toplevel(self.root)
        dlg.title(self.t("edit_student") if existing else self.t("add_student"))
        dlg.geometry("480x540")
        dlg.minsize(440, 500)
        dlg.transient(self.root)
        dlg.grab_set()
        stu_btn_bar = ttk.Frame(dlg, padding=(16, 8))
        stu_btn_bar.pack(side=BOTTOM, fill=X)
        f = ttk.Frame(dlg, padding=16)
        f.pack(fill=BOTH, expand=YES)

        auto_id = tk.BooleanVar(value=not bool(existing))
        sid_var = tk.StringVar(value=(existing or {}).get("student_id", self.db.unique_student_id()))
        _fn, _ln = split_full_name((existing or {}).get("name", ""))
        first_var = tk.StringVar(value=_fn)
        last_var = tk.StringVar(value=_ln)
        name_var = tk.StringVar(value=(existing or {}).get("name", ""))  # composed
        notes_var = tk.StringVar(value=(existing or {}).get("notes") or "")

        id_row = ttk.Frame(f)
        id_row.pack(fill=X, pady=4)
        ttk.Label(id_row, text=self.t("student_id")).pack(anchor=W)
        id_entry = ttk.Entry(id_row, textvariable=sid_var)
        id_entry.pack(fill=X, pady=2)
        ttk.Checkbutton(
            id_row, text=self.t("manual_id"),
            variable=auto_id,
            command=lambda: (
                sid_var.set(self.db.unique_student_id()) if not auto_id.get() else None,
                id_entry.configure(state="disabled" if not auto_id.get() else "normal"),
            ),
        ).pack(anchor=W)
        # default: auto mode disables manual unless checked as manual
        # Interpret: checked "manual_id" => enable entry; unchecked => auto regenerate
        def toggle_id():
            if auto_id.get():
                id_entry.configure(state="normal")
            else:
                sid_var.set(self.db.unique_student_id())
                id_entry.configure(state="disabled")
        # Fix semantics: auto_id True means auto-generate (checkbox text is manual - invert)
        # Simpler UX: checkbox "Enter ID manually"
        auto_id.set(False if not existing else True)
        manual_var = tk.BooleanVar(value=bool(existing))
        def on_manual():
            if manual_var.get():
                id_entry.configure(state="normal")
            else:
                sid_var.set(self.db.unique_student_id())
                id_entry.configure(state="disabled")
        for w in id_row.pack_slaves():
            if isinstance(w, ttk.Checkbutton):
                w.destroy()
        ttk.Checkbutton(id_row, text=self.t("manual_id"), variable=manual_var, command=on_manual).pack(anchor=W)
        ttk.Button(id_row, text=self.t("generate"), width=10, command=lambda: sid_var.set(self.db.unique_student_id())).pack(anchor=E)
        if not existing:
            id_entry.configure(state="disabled")

        lang = self.settings.get("language", "English")
        ttk.Label(f, text="First name *").pack(anchor=W)
        first_entry = ttk.Entry(f, textvariable=first_var)
        first_entry.pack(fill=X, pady=2)
        if not first_var.get():
            add_placeholder(first_entry, "Type first name here…")
        name_suggest = tk.Listbox(f, height=6)
        name_suggest.pack_forget()
        bind_autocomplete(
            first_entry,
            name_suggest,
            lambda q: suggest_first_names(q, lang),
            on_accept=lambda v: first_var.set(v),
        )

        ttk.Label(f, text="Last name (optional)").pack(anchor=W, pady=(6, 0))
        ttk.Entry(f, textvariable=last_var).pack(fill=X, pady=2)

        ttk.Label(f, text=self.t("class_group")).pack(anchor=W, pady=(6, 0))
        classes = self.db.list_classes()
        class_map = {f"{c['id']}: {c['name']}": c["id"] for c in classes}
        class_map["—"] = None
        class_var = tk.StringVar()
        if existing and existing.get("class_id"):
            for k, v in class_map.items():
                if v == existing["class_id"]:
                    class_var.set(k)
                    break
        else:
            class_var.set("—")
        ttk.Combobox(f, textvariable=class_var, values=list(class_map.keys()), state="readonly").pack(fill=X, pady=4)

        ttk.Label(f, text=self.t("description")).pack(anchor=W)
        ttk.Entry(f, textvariable=notes_var).pack(fill=X, pady=4)

        def save():
            fn = entry_value(first_entry) or first_var.get().strip()
            if not fn or fn.startswith("Type "):
                messagebox.showerror(self.t("error"), "First name is required")
                return
            full = compose_full_name(fn, last_var.get())
            # localize first name for display storage when FA UI prefers FA form
            if lang == "فارسی":
                full = compose_full_name(localize_first_name(fn, "فارسی"), last_var.get())
            final_id = sid_var.get().strip() if manual_var.get() else (sid_var.get().strip() or self.db.unique_student_id())
            if not manual_var.get() and not existing:
                final_id = self.db.unique_student_id() if id_entry.cget("state") == "disabled" else sid_var.get().strip()
            cid = class_map.get(class_var.get())
            actor = self.user["username"]
            if existing:
                ok, msg = self.db.update_student(existing["id"], final_id or sid_var.get(), full, cid, notes_var.get(), actor=actor)
            else:
                sid = sid_var.get().strip() if manual_var.get() else ""
                ok, msg = self.db.add_student(sid, full, cid, notes_var.get(), actor=actor)
            if ok:
                messagebox.showinfo(self.t("success"), self.t("student_saved"))
                dlg.destroy()
                self._refresh_students()
            else:
                messagebox.showerror(self.t("error"), msg)

        # use bottom bar if present, else pack on form
        try:
            ttk.Button(stu_btn_bar, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(side=RIGHT, padx=4)
            ttk.Button(stu_btn_bar, text="Cancel", bootstyle="secondary-outline", command=dlg.destroy).pack(side=RIGHT, padx=4)
        except Exception:
            ttk.Button(f, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(pady=12)

    def _delete_student(self) -> None:
        pk = self._selected_student_pk()
        if not pk:
            return
        if messagebox.askyesno(self.t("warning"), self.t("confirm_delete_student")):
            self.db.delete_student(pk)
            self._refresh_students()
            messagebox.showinfo(self.t("success"), self.t("student_deleted"))


    def _import_batch_excel(self) -> None:
        from tkinter import filedialog
        path = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx *.xls")])
        if not path:
            return
        try:
            classes, students = self.export_svc.parse_batch_excel(path)
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))
            return
        # create classes first
        name_to_id = {c["name"]: c["id"] for c in self.db.list_classes()}
        created_c = 0
        for cl in classes:
            if cl["name"] in name_to_id:
                continue
            # optional department match
            dept_id = None
            dept_name = cl.get("department") or ""
            if dept_name:
                for d in self.db.list_departments():
                    if d["name"].lower() == dept_name.lower():
                        dept_id = d["id"]
                        break
                if dept_id is None:
                    try:
                        dept_id = self.db.add_department(dept_name, actor=self.user["username"])
                    except Exception:
                        dept_id = None
            cid = self.db.add_class(
                cl["name"],
                code=cl.get("code") or "",
                description=cl.get("description") or "",
                actor=self.user["username"],
                department_id=dept_id,
            )
            name_to_id[cl["name"]] = cid
            created_c += 1
        # refresh map with codes
        code_to_id = {}
        for c in self.db.list_classes():
            name_to_id[c["name"]] = c["id"]
            if c.get("code"):
                code_to_id[str(c["code"])] = c["id"]
        lines = []
        class_for_lines = None
        # Group students by class and bulk import
        by_class: dict = {}
        for s in students:
            cid = None
            if s.get("class_name") and s["class_name"] in name_to_id:
                cid = name_to_id[s["class_name"]]
            elif s.get("class_code") and s["class_code"] in code_to_id:
                cid = code_to_id[s["class_code"]]
            by_class.setdefault(cid, []).append(f"{s.get('student_id') or ''},{s['name']}")
        imported = 0
        for cid, lines in by_class.items():
            imported += self.db.bulk_import_students(lines, cid, actor=self.user["username"])
        messagebox.showinfo(
            self.t("success"),
            f"Classes created: {created_c}\\nStudents imported: {imported}",
        )
        self._refresh_students()
        if hasattr(self, "_refresh_classes"):
            self._refresh_classes()

    def _import_students(self) -> None:
        from tkinter import filedialog
        import json
        import csv

        dlg = ttk.Toplevel(self.root)
        dlg.title(self.t("import_students"))
        dlg.geometry("560x460")
        dlg.transient(self.root)
        dlg.grab_set()
        f = ttk.Frame(dlg, padding=12)
        f.pack(fill=BOTH, expand=YES)
        ttk.Label(
            f,
            text="Paste list (ID,Name per line)  |  or load .txt / .csv / .json",
            wraplength=520,
        ).pack(anchor=W)
        txt = tk.Text(f, height=14)
        txt.pack(fill=BOTH, expand=YES, pady=6)

        classes = self.db.list_classes()
        class_map = {"—": None}
        class_map.update({f"{c['id']}: {c['name']}": c["id"] for c in classes})
        cv = tk.StringVar(value="—")
        ttk.Label(f, text=self.t("class_group")).pack(anchor=W)
        ttk.Combobox(f, textvariable=cv, values=list(class_map.keys()), state="readonly").pack(fill=X)

        def load_file():
            path = filedialog.askopenfilename(
                filetypes=[
                    ("All supported", "*.txt *.csv *.json"),
                    ("Text", "*.txt"),
                    ("CSV", "*.csv"),
                    ("JSON", "*.json"),
                ]
            )
            if not path:
                return
            try:
                if path.lower().endswith(".json"):
                    with open(path, "r", encoding="utf-8") as fh:
                        data = json.load(fh)
                    lines = []
                    if isinstance(data, list):
                        for item in data:
                            if isinstance(item, dict):
                                sid = item.get("student_id") or item.get("id") or ""
                                name = item.get("name") or item.get("full_name") or ""
                                lines.append(f"{sid},{name}")
                            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                                lines.append(f"{item[0]},{item[1]}")
                    txt.delete("1.0", END)
                    txt.insert("1.0", "\n".join(lines))
                elif path.lower().endswith(".csv"):
                    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
                        reader = csv.reader(fh)
                        rows = list(reader)
                    # skip header if looks like header
                    if rows and any(h.lower() in ("name", "student_id", "id") for h in rows[0]):
                        rows = rows[1:]
                    lines = [",".join(r[:2]) for r in rows if r]
                    txt.delete("1.0", END)
                    txt.insert("1.0", "\n".join(lines))
                else:
                    with open(path, "r", encoding="utf-8") as fh:
                        content = fh.read()
                    txt.delete("1.0", END)
                    txt.insert("1.0", content)
            except Exception as e:
                messagebox.showerror(self.t("error"), str(e))

        def do_import():
            raw = txt.get("1.0", END)
            # support paste with various separators
            lines = []
            for line in raw.splitlines():
                line = line.strip()
                if not line:
                    continue
                lines.append(line)
            n = self.db.bulk_import_students(lines, class_map.get(cv.get()), actor=self.user["username"])
            messagebox.showinfo(self.t("success"), f"Imported: {n}")
            dlg.destroy()
            self._refresh_students()

        btnrow = ttk.Frame(f)
        btnrow.pack(fill=X, pady=8)
        ttk.Button(btnrow, text="Load file…", bootstyle="info-outline", command=load_file).pack(side=LEFT, padx=4)
        ttk.Button(btnrow, text=self.t("save"), bootstyle=SUCCESS, command=do_import).pack(side=LEFT, padx=4)


    def _student_profile(self) -> None:
        pk = self._selected_student_pk()
        if not pk:
            messagebox.showwarning(self.t("warning"), "Select a student")
            return
        stu = self.db.get_student(pk)
        if not stu:
            return
        records = self.db.list_attendance(student_pk=pk)
        dlg = ttk.Toplevel(self.root)
        dlg.title(f"Profile — {stu.get('name')}")
        dlg.geometry("640x520")
        dlg.minsize(560, 440)
        f = ttk.Frame(dlg, padding=12)
        f.pack(fill=BOTH, expand=YES)
        ttk.Label(f, text=f"{stu.get('name')}  ·  {stu.get('student_id')}", font=("Segoe UI", 13, "bold")).pack(anchor=W)
        ttk.Label(f, text=f"Class: {stu.get('class_name') or '—'}", bootstyle="secondary").pack(anchor=W, pady=(0, 8))
        # counts
        counts = {"Present": 0, "Absent": 0, "Late": 0, "Excused": 0}
        for r in records:
            st = r.get("status") or ""
            if st in counts:
                counts[st] += 1
        info = "  |  ".join(f"{k}: {v}" for k, v in counts.items())
        ttk.Label(f, text=info).pack(anchor=W, pady=4)
        canvas = tk.Canvas(f, height=180, highlightthickness=0)
        canvas.pack(fill=X, pady=8)
        total = sum(counts.values()) or 1
        colors = {"Present": "#22c55e", "Absent": "#ef4444", "Late": "#f59e0b", "Excused": "#3b82f6"}
        x = 20
        for k, v in counts.items():
            w = max(8, int(200 * (v / total)))
            canvas.create_rectangle(x, 40, x + w, 120, fill=colors[k], width=0)
            canvas.create_text(x + w / 2, 130, text=f"{k}\n{v}", fill="#64748b", font=("Segoe UI", 8))
            x += w + 16
        # recent list
        cols = ("date", "class", "status")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=8)
        for c in cols:
            tree.heading(c, text=c, anchor=CENTER)
            tree.column(c, width=140, anchor=CENTER)
        tree.pack(fill=BOTH, expand=YES, pady=6)
        for r in records[:50]:
            tree.insert("", END, values=(r.get("session_date"), r.get("class_name") or "", r.get("status")))


    def _tab_classes(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('classes')}  ")

        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=X, pady=(0, 8))
        ttk.Button(toolbar, text=self.t("add_class"), bootstyle=SUCCESS, command=self._add_class_dialog).pack(side=LEFT)

        cols = ("id", "code", "name", "department", "student_count", "description")
        self.cls_tree = ttk.Treeview(frame, columns=cols, show="headings", height=14, bootstyle="info")
        headers = ["ID", self.t("class_code"), self.t("class_name"), "Department", self.t("students"), self.t("description")]
        for c, h in zip(cols, headers):
            self.cls_tree.heading(c, text=h, anchor=CENTER)
            self.cls_tree.column(c, width=100 if c != "description" else 160, anchor=CENTER)
        self._enable_tree_sort(self.cls_tree, cols, dict(zip(cols, headers)))
        self.cls_tree.pack(fill=BOTH, expand=YES)

        act = ttk.Frame(frame)
        act.pack(fill=X, pady=6)
        ttk.Button(act, text=self.t("edit"), command=self._edit_class).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("delete"), bootstyle="danger-outline", command=self._delete_class).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("refresh"), command=self._refresh_classes).pack(side=RIGHT)
        self._refresh_classes()

    def _refresh_classes(self) -> None:
        for i in self.cls_tree.get_children():
            self.cls_tree.delete(i)
        allowed = self._allowed_class_ids()
        lang = self.settings.get("language", "English")
        for c in self.db.list_classes():
            if allowed is not None and c["id"] not in allowed:
                continue
            disp = localize_subject(c["name"], lang)
            dname = localize_department(c.get("department_name") or "", lang) if c.get("department_name") else "—"
            self.cls_tree.insert(
                "", END,
                values=(c["id"], c.get("code") or "", disp, dname, c["student_count"], c.get("description") or ""),
            )

    def _selected_class_id(self) -> Optional[int]:
        sel = self.cls_tree.selection()
        if not sel:
            return None
        return int(self.cls_tree.item(sel[0])["values"][0])

    def _add_class_dialog(self, existing: Optional[Dict] = None) -> None:
        dlg = ttk.Toplevel(self.root)
        dlg.title(self.t("add_class") if not existing else self.t("edit"))
        dlg.geometry("520x580")
        dlg.minsize(480, 540)
        dlg.transient(self.root)
        dlg.grab_set()
        # Bottom bar first → Save always visible even with autocomplete open
        class_btn_bar = ttk.Frame(dlg, padding=(16, 8))
        class_btn_bar.pack(side=BOTTOM, fill=X)
        f = ttk.Frame(dlg, padding=16)
        f.pack(fill=BOTH, expand=YES)

        name_v = tk.StringVar(value=(existing or {}).get("name", ""))
        code_v = tk.StringVar(value=(existing or {}).get("code") or self.db.unique_class_code())
        desc_v = tk.StringVar(value=(existing or {}).get("description") or "")
        manual_code = tk.BooleanVar(value=bool(existing and existing.get("code")))

        ttk.Label(f, text=self.t("class_name")).pack(anchor=W)
        name_entry = ttk.Entry(f, textvariable=name_v)
        name_entry.pack(fill=X, pady=4)
        if not (existing and existing.get("name")):
            add_placeholder(name_entry, "Type class name here…")

        # Listbox directly under name; pack_forget removes gap
        suggest_list = tk.Listbox(f, height=6)
        # do not pack yet
        bind_autocomplete(
            name_entry,
            suggest_list,
            lambda q: suggest_subjects(q, self.settings.get("language", "English")),
            on_accept=lambda v: name_v.set(v),
        )

        ttk.Label(f, text=self.t("class_code")).pack(anchor=W)
        code_entry = ttk.Entry(f, textvariable=code_v)
        code_entry.pack(fill=X, pady=2)
        def on_manual_code():
            if manual_code.get():
                code_entry.configure(state="normal")
            else:
                code_v.set(self.db.unique_class_code())
                code_entry.configure(state="disabled")
        ttk.Checkbutton(f, text=self.t("manual_id"), variable=manual_code, command=on_manual_code).pack(anchor=W)
        ttk.Button(f, text=self.t("generate"), command=lambda: code_v.set(self.db.unique_class_code())).pack(anchor=E)
        if not existing:
            code_entry.configure(state="disabled")

        depts = self.db.list_departments()
        dmap = {"—": None}
        dmap.update({f"{d['id']}: {d['name']}": d["id"] for d in depts})
        self._class_dept_var = tk.StringVar(value="—")
        if existing and existing.get("department_id"):
            for k, v in dmap.items():
                if v == existing["department_id"]:
                    self._class_dept_var.set(k)
                    break
        ttk.Label(f, text="Department").pack(anchor=W)
        # Head only sees/uses own department
        if self.user.get("role") == "head" and self.user.get("department_id"):
            dmap = {
                k: v for k, v in dmap.items()
                if v is None or v == self.user.get("department_id")
            }
            for k, v in dmap.items():
                if v == self.user.get("department_id"):
                    self._class_dept_var.set(k)
                    break
        ttk.Combobox(f, textvariable=self._class_dept_var, values=list(dmap.keys()), state="readonly").pack(fill=X, pady=4)

        ttk.Label(f, text=self.t("description")).pack(anchor=W)
        ttk.Entry(f, textvariable=desc_v).pack(fill=X, pady=4)

        def save():
            cname = entry_value(name_entry) if "name_entry" in dir() else name_v.get().strip()
            cname = cname or name_v.get().strip()
            if not cname or cname.startswith("Type "):
                messagebox.showerror(self.t("error"), self.t("fields_required"))
                return
            name_v.set(cname)
            code = code_v.get().strip() if manual_code.get() else (code_v.get().strip() or "")
            actor = self.user["username"]
            # department from optional combobox if present
            dept_id = None
            if hasattr(self, "_class_dept_var"):
                raw = self._class_dept_var.get()
                if raw and raw != "—":
                    try:
                        dept_id = int(raw.split(":")[0])
                    except Exception:
                        dept_id = None
            if existing:
                self.db.update_class(
                    existing["id"], name_v.get(), code, desc_v.get(),
                    actor=actor, department_id=dept_id,
                )
            else:
                self.db.add_class(
                    name_v.get(), code if manual_code.get() else "", desc_v.get(),
                    actor=actor, department_id=dept_id,
                )
            messagebox.showinfo(self.t("success"), self.t("class_saved"))
            dlg.destroy()
            self._refresh_classes()
            if hasattr(self, "stu_class_combo"):
                self._refresh_students()
            if hasattr(self, "att_class_combo"):
                self._reload_att_classes()

        ttk.Button(class_btn_bar, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(side=RIGHT, padx=4)
        ttk.Button(class_btn_bar, text="Cancel", bootstyle="secondary-outline", command=dlg.destroy).pack(side=RIGHT, padx=4)

    def _edit_class(self) -> None:
        cid = self._selected_class_id()
        if not cid:
            return
        c = self.db.get_class(cid)
        if c:
            self._add_class_dialog(c)

    def _delete_class(self) -> None:
        cid = self._selected_class_id()
        if not cid:
            return
        if messagebox.askyesno(self.t("warning"), self.t("class_deleted") + "?"):
            self.db.delete_class(cid)
            self._refresh_classes()

    # ═══════════════════════ ATTENDANCE ══════════════════════════
    def _tab_attendance(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('attendance')}  ")

        mode_frame = ttk.Frame(frame)
        mode_frame.pack(fill=X, pady=4)
        self.att_mode = tk.StringVar(value="list")
        ttk.Radiobutton(mode_frame, text=self.t("mode_from_list"), variable=self.att_mode, value="list", command=self._switch_att_mode).pack(side=LEFT, padx=8)
        ttk.Radiobutton(mode_frame, text=self.t("mode_manual"), variable=self.att_mode, value="manual", command=self._switch_att_mode).pack(side=LEFT, padx=8)

        # --- From list panel ---
        self.list_panel = ttk.Labelframe(frame, text=self.t("mode_from_list"), padding=12)
        self.list_panel.pack(fill=BOTH, expand=YES, pady=6)

        row = ttk.Frame(self.list_panel)
        row.pack(fill=X)
        ttk.Label(row, text=self.t("select_class")).pack(side=LEFT)
        self.att_class_var = tk.StringVar()
        self.att_class_combo = ttk.Combobox(row, textvariable=self.att_class_var, width=28, state="readonly")
        self.att_class_combo.pack(side=LEFT, padx=8)
        ttk.Label(row, text=self.t("session_date")).pack(side=LEFT, padx=(12, 0))
        self.att_date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(row, textvariable=self.att_date_var, width=14).pack(side=LEFT, padx=4)
        ttk.Button(row, text=self.t("start_session"), bootstyle=SUCCESS, command=self._start_session).pack(side=LEFT, padx=12)

        self.session_info = ttk.Label(self.list_panel, text="", font=("Segoe UI", 11))
        self.session_info.pack(pady=8)

        self.current_stu_label = ttk.Label(self.list_panel, text="", font=("Segoe UI", 18, "bold"))
        self.current_stu_label.pack(pady=12)

        btn_row = ttk.Frame(self.list_panel)
        btn_row.pack(pady=8)
        for status, style in [("Present", SUCCESS), ("Absent", DANGER), ("Late", WARNING), ("Excused", "info")]:
            ttk.Button(
                btn_row, text=self.t(f"mark_{status.lower()}") if status != "Excused" else self.t("mark_excused"),
                bootstyle=style, width=12,
                command=lambda s=status: self._session_mark(s),
            ).pack(side=LEFT, padx=6)

        nav = ttk.Frame(self.list_panel)
        nav.pack(pady=6)
        ttk.Button(nav, text=self.t("prev_student"), command=lambda: self._session_nav(-1)).pack(side=LEFT, padx=4)
        ttk.Button(nav, text=self.t("skip"), command=lambda: self._session_nav(1)).pack(side=LEFT, padx=4)
        ttk.Button(nav, text=self.t("next_student"), command=lambda: self._session_nav(1)).pack(side=LEFT, padx=4)
        ttk.Button(nav, text=self.t("finish_session"), bootstyle="secondary", command=self._finish_session).pack(side=LEFT, padx=12)
        ttk.Button(nav, text="Mark All Present", bootstyle="success-outline", command=self._mark_all_present).pack(side=LEFT, padx=8)

        self._session_students: List[Dict] = []
        self._session_index = 0
        self._session_id: Optional[int] = None

        # --- Manual panel ---
        self.manual_panel = ttk.Labelframe(frame, text=self.t("mode_manual"), padding=12)
        # packed on demand

        mf = ttk.Frame(self.manual_panel)
        mf.pack(fill=X)
        ttk.Label(mf, text=self.t("manual_name")).grid(row=0, column=0, sticky=W, pady=4)
        self.manual_name = tk.StringVar()
        ttk.Entry(mf, textvariable=self.manual_name, width=30).grid(row=0, column=1, pady=4, padx=6)
        ttk.Label(mf, text=self.t("date")).grid(row=1, column=0, sticky=W, pady=4)
        self.manual_date = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(mf, textvariable=self.manual_date, width=16).grid(row=1, column=1, sticky=W, pady=4, padx=6)
        ttk.Label(mf, text=self.t("status")).grid(row=2, column=0, sticky=W, pady=4)
        self.manual_status = tk.StringVar(value="Present")
        sf = ttk.Frame(mf)
        sf.grid(row=2, column=1, sticky=W)
        for s in ATTENDANCE_STATUSES:
            ttk.Radiobutton(sf, text=s, variable=self.manual_status, value=s).pack(side=LEFT, padx=4)
        ttk.Button(self.manual_panel, text=self.t("save_mark"), bootstyle=SUCCESS, command=self._manual_mark).pack(pady=12)

        self._reload_att_classes()
        self._switch_att_mode()

    def _reload_att_classes(self) -> None:
        classes = self.db.list_classes()
        allowed = self._allowed_class_ids()
        lang = self.settings.get("language", "English")
        vals = []
        for c in classes:
            if allowed is not None and c["id"] not in allowed:
                continue
            vals.append(
                f"{c['id']}: {localize_subject(c['name'], lang)} ({c['student_count']})"
            )
        self.att_class_combo["values"] = vals
        if vals:
            self.att_class_var.set(vals[0])
        else:
            self.att_class_var.set("")

    def _switch_att_mode(self) -> None:
        if self.att_mode.get() == "list":
            self.manual_panel.pack_forget()
            self.list_panel.pack(fill=BOTH, expand=YES, pady=6)
        else:
            self.list_panel.pack_forget()
            self.manual_panel.pack(fill=BOTH, expand=YES, pady=6)

    def _start_session(self) -> None:
        val = self.att_class_var.get()
        if not val:
            messagebox.showwarning(self.t("warning"), self.t("no_class_selected"))
            return
        try:
            class_id = int(val.split(":")[0])
        except Exception:
            return
        allowed = self._allowed_class_ids()
        if allowed is not None and class_id not in allowed:
            messagebox.showerror(self.t("error"), "You are not assigned to this class.")
            return
        students = self.db.list_students(class_id=class_id)
        if not students:
            messagebox.showwarning(self.t("warning"), self.t("no_students"))
            return
        self._session_students = students
        self._session_index = 0
        self._session_id = self.db.create_session(
            class_id, self.att_date_var.get(), created_by=self.user["username"]
        )
        self._show_current_student()

    def _show_current_student(self) -> None:
        if not self._session_students:
            return
        i = self._session_index
        total = len(self._session_students)
        if i < 0 or i >= total:
            self._finish_session()
            return
        s = self._session_students[i]
        self.session_info.configure(text=f"{self.t('session_progress')}: {i + 1} / {total}")
        self.current_stu_label.configure(text=f"{s['name']}\n{s['student_id']}")

    def _session_mark(self, status: str) -> None:
        if not self._session_students or self._session_id is None:
            return
        s = self._session_students[self._session_index]
        self.db.mark_attendance(
            session_id=self._session_id,
            student_pk=s["id"],
            student_name=s["name"],
            status=status,
            marked_by=self.user["username"],
        )
        self._session_index += 1
        if self._session_index >= len(self._session_students):
            self._finish_session()
        else:
            self._show_current_student()

    def _session_nav(self, delta: int) -> None:
        if not self._session_students:
            return
        self._session_index = max(0, min(len(self._session_students) - 1, self._session_index + delta))
        self._show_current_student()


    def _apply_attendance_rules(self, student_pk, student_name: str, status: str) -> None:
        """Simple configurable rules: absence streak warning."""
        try:
            n = int(self.settings.get("rule_absent_warn") or 3)
        except Exception:
            n = 3
        if status != "Absent" or not student_pk:
            return
        try:
            recs = self.db.list_attendance(student_pk=student_pk)
            streak = 0
            for r in recs[:20]:
                if r.get("status") == "Absent":
                    streak += 1
                else:
                    break
            if streak >= n:
                messagebox.showwarning(
                    "Rule alert",
                    f"{student_name}: {streak} absences (threshold {n}).",
                )
        except Exception:
            pass

    def _mark_all_present(self) -> None:
        if not self._session_students or self._session_id is None:
            return
        if not messagebox.askyesno(self.t("warning"), "Mark remaining students Present?"):
            return
        while self._session_index < len(self._session_students):
            s = self._session_students[self._session_index]
            self.db.mark_attendance(
                session_id=self._session_id,
                student_pk=s["id"],
                student_name=s["name"],
                status="Present",
                marked_by=self.user["username"],
            )
            self._session_index += 1
        self._finish_session()

    def _finish_session(self) -> None:

        self.session_info.configure(text=self.t("session_done"))
        self.current_stu_label.configure(text="")
        self._session_students = []
        self._session_id = None
        messagebox.showinfo(self.t("success"), self.t("session_done"))

    def _manual_mark(self) -> None:
        name = self.manual_name.get().strip()
        if not name:
            messagebox.showerror(self.t("error"), self.t("fields_required"))
            return
        # try resolve student by id or name
        students = self.db.list_students(query=name)
        student_pk = students[0]["id"] if len(students) == 1 else None
        display_name = students[0]["name"] if student_pk else name
        self.db.mark_attendance(
            session_id=None,
            student_pk=student_pk,
            student_name=display_name,
            status=self.manual_status.get(),
            marked_by=self.user["username"],
            session_date=self.manual_date.get(),
        )
        messagebox.showinfo(self.t("success"), self.t("attendance_saved"))
        self.manual_name.set("")

    # ═══════════════════════ HISTORY ═════════════════════════════

    def _tab_leaves(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text="  Leaves  ")
        bar = ttk.Frame(frame)
        bar.pack(fill=X)
        ttk.Button(bar, text="New Leave Request", bootstyle=SUCCESS, command=self._new_leave).pack(side=LEFT, padx=2)
        ttk.Button(bar, text="Approve", bootstyle="info", command=lambda: self._set_leave("Approved")).pack(side=LEFT, padx=2)
        ttk.Button(bar, text="Reject", bootstyle="danger-outline", command=lambda: self._set_leave("Rejected")).pack(side=LEFT, padx=2)
        ttk.Button(bar, text=self.t("refresh"), command=self._refresh_leaves).pack(side=RIGHT)
        cols = ("id", "student", "start", "end", "reason", "status", "by")
        self.leave_tree = ttk.Treeview(frame, columns=cols, show="headings", height=14, bootstyle="info")
        for c in cols:
            self.leave_tree.heading(c, text=c, anchor=CENTER)
            self.leave_tree.column(c, width=100, anchor=CENTER)
        self.leave_tree.pack(fill=BOTH, expand=YES, pady=8)
        self._refresh_leaves()

    def _refresh_leaves(self) -> None:
        if not hasattr(self, "leave_tree"):
            return
        for i in self.leave_tree.get_children():
            self.leave_tree.delete(i)
        for r in self.db.list_leaves():
            self.leave_tree.insert(
                "", END,
                values=(
                    r["id"], r.get("student_name"), r.get("start_date"), r.get("end_date"),
                    r.get("reason") or "", r.get("status"), r.get("created_by") or "",
                ),
            )

    def _new_leave(self) -> None:
        dlg = ttk.Toplevel(self.root)
        dlg.title("New Leave")
        dlg.geometry("460x420")
        dlg.minsize(420, 380)
        dlg.transient(self.root)
        dlg.grab_set()
        btn_bar = ttk.Frame(dlg, padding=(12, 8))
        btn_bar.pack(side=BOTTOM, fill=X)
        f = ttk.Frame(dlg, padding=12)
        f.pack(fill=BOTH, expand=YES)
        name_v, start_v, end_v, reason_v = tk.StringVar(), tk.StringVar(), tk.StringVar(), tk.StringVar()
        start_v.set(datetime.now().strftime("%Y-%m-%d"))
        end_v.set(datetime.now().strftime("%Y-%m-%d"))
        ttk.Label(f, text="Student name").pack(anchor=W)
        name_entry = ttk.Entry(f, textvariable=name_v)
        name_entry.pack(fill=X, pady=2)
        leave_suggest = tk.Listbox(f, height=6)
        leave_suggest.pack_forget()

        def _leave_suggest(q: str):
            hits = self.db.list_students(query=q)[:15]
            return [f"{s['name']}  ({s.get('student_id') or ''})" for s in hits]

        def _leave_accept(val: str):
            name_v.set(val.split("  (")[0].strip())

        bind_autocomplete(name_entry, leave_suggest, _leave_suggest, on_accept=_leave_accept)

        for label, var in [("Start YYYY-MM-DD", start_v), ("End YYYY-MM-DD", end_v), ("Reason", reason_v)]:
            ttk.Label(f, text=label).pack(anchor=W, pady=(6, 0))
            ttk.Entry(f, textvariable=var).pack(fill=X, pady=2)

        def save():
            if not name_v.get().strip():
                messagebox.showerror(self.t("error"), "Student name required")
                return
            students = self.db.list_students(query=name_v.get().strip())
            pk = students[0]["id"] if students else None
            display = students[0]["name"] if students else name_v.get().strip()
            self.db.add_leave(pk, display, start_v.get(), end_v.get(), reason_v.get(), self.user["username"])
            dlg.destroy()
            self._refresh_leaves()
            self._update_alerts()

        ttk.Button(btn_bar, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(side=RIGHT, padx=4)
        ttk.Button(btn_bar, text="Cancel", bootstyle="secondary-outline", command=dlg.destroy).pack(side=RIGHT, padx=4)

    def _set_leave(self, status: str) -> None:
        sel = self.leave_tree.selection()
        if not sel:
            return
        lid = int(self.leave_tree.item(sel[0])["values"][0])
        self.db.set_leave_status(lid, status, actor=self.user["username"])
        self._refresh_leaves()
        self._update_alerts()


    def _tab_calendar(self) -> None:
        """Monthly attendance calendar by class or student."""
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text="  Calendar  ")

        bar = ttk.Frame(frame)
        bar.pack(fill=X, pady=(0, 8))
        now = datetime.now()
        self.cal_year = tk.IntVar(value=now.year)
        self.cal_month = tk.IntVar(value=now.month)
        ttk.Label(bar, text="Year").pack(side=LEFT)
        ttk.Spinbox(bar, from_=2020, to=2035, textvariable=self.cal_year, width=6).pack(side=LEFT, padx=4)
        ttk.Label(bar, text="Month").pack(side=LEFT)
        ttk.Spinbox(bar, from_=1, to=12, textvariable=self.cal_month, width=4).pack(side=LEFT, padx=4)

        classes = self.db.list_classes()
        allowed = self._allowed_class_ids()
        opts = ["All classes"]
        self._cal_class_map = {"All classes": None}
        lang = self.settings.get("language", "English")
        for c in classes:
            if allowed is not None and c["id"] not in allowed:
                continue
            label = f"{c['id']}: {localize_subject(c['name'], lang)}"
            opts.append(label)
            self._cal_class_map[label] = c["id"]
        self.cal_class = tk.StringVar(value=opts[0])
        ttk.Combobox(bar, textvariable=self.cal_class, values=opts, state="readonly", width=28).pack(side=LEFT, padx=8)

        self.cal_student_q = tk.StringVar()
        ttk.Entry(bar, textvariable=self.cal_student_q, width=18).pack(side=LEFT, padx=4)
        ttk.Button(bar, text=self.t("search"), command=self._render_calendar).pack(side=LEFT, padx=4)
        ttk.Button(bar, text=self.t("refresh"), command=self._render_calendar).pack(side=RIGHT)

        # Color legend
        leg = ttk.Frame(frame)
        leg.pack(fill=X)
        for txt, col in [("Present", "#22c55e"), ("Absent", "#ef4444"), ("Late", "#f59e0b"), ("Excused", "#3b82f6")]:
            ttk.Label(leg, text=f"  {txt}  ", bootstyle="secondary").pack(side=LEFT, padx=4)

        self.cal_canvas = tk.Canvas(frame, height=360, highlightthickness=0, bg="#0f172a" if self.settings.get("theme") == "darkly" else "#f8fafc")
        self.cal_canvas.pack(fill=BOTH, expand=YES, pady=8)
        self._render_calendar()

    def _render_calendar(self) -> None:
        if not hasattr(self, "cal_canvas"):
            return
        c = self.cal_canvas
        c.delete("all")
        try:
            year = int(self.cal_year.get())
            month = int(self.cal_month.get())
        except Exception:
            return
        class_id = self._cal_class_map.get(self.cal_class.get())
        student_pk = None
        q = (self.cal_student_q.get() or "").strip()
        if q:
            found = self.db.list_students(query=q)
            if len(found) == 1:
                student_pk = found[0]["id"]
        try:
            rows = self.db.monthly_attendance_matrix(year, month, class_id=class_id, student_pk=student_pk)
        except Exception as e:
            c.create_text(20, 20, anchor=W, text=str(e), fill="#ef4444")
            return

        # Build day -> list of statuses
        by_day = {}
        for r in rows:
            d = (r.get("session_date") or "")[-2:]
            try:
                day = int(d)
            except Exception:
                continue
            by_day.setdefault(day, []).append(r)

        import calendar as _cal
        weeks = _cal.monthcalendar(year, month)
        w = max(c.winfo_width(), 700)
        h = max(c.winfo_height(), 340)
        if w < 100:
            w = 700
        cell_w = (w - 20) / 7
        cell_h = (h - 40) / max(len(weeks), 1)
        days_h = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        status_color = {
            "Present": "#22c55e",
            "Absent": "#ef4444",
            "Late": "#f59e0b",
            "Excused": "#3b82f6",
        }
        for i, name in enumerate(days_h):
            c.create_text(10 + i * cell_w + cell_w / 2, 14, text=name, fill="#64748b", font=("Segoe UI", 9, "bold"))
        for wi, week in enumerate(weeks):
            for di, day in enumerate(week):
                x1 = 10 + di * cell_w
                y1 = 28 + wi * cell_h
                x2 = x1 + cell_w - 4
                y2 = y1 + cell_h - 4
                c.create_rectangle(x1, y1, x2, y2, outline="#cbd5e1", fill="#ffffff" if self.settings.get("theme") != "darkly" else "#1e293b")
                if day == 0:
                    continue
                c.create_text(x1 + 12, y1 + 12, text=str(day), fill="#94a3b8", font=("Segoe UI", 9))
                marks = by_day.get(day, [])
                if not marks:
                    continue
                # summarize dominant status
                counts = {}
                for m in marks:
                    st = m.get("status") or "?"
                    counts[st] = counts.get(st, 0) + 1
                top = max(counts, key=counts.get)
                col = status_color.get(top, "#94a3b8")
                c.create_oval(x1 + cell_w / 2 - 14, y1 + cell_h / 2 - 8, x1 + cell_w / 2 + 14, y1 + cell_h / 2 + 12, fill=col, width=0)
                c.create_text(x1 + cell_w / 2, y1 + cell_h / 2 + 2, text=str(counts[top]), fill="white", font=("Segoe UI", 9, "bold"))


    def _tab_terms(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text="  Terms  ")
        bar = ttk.Frame(frame)
        bar.pack(fill=X)
        # Code like 40502 = year 1405 semester 02 (Bahman)
        default_code = default_term_code()
        self.term_code = tk.StringVar(value=default_code)
        self.term_name = tk.StringVar(value=term_code_label(default_code))
        ttk.Label(bar, text="Code").pack(side=LEFT)
        code_entry = ttk.Entry(bar, textvariable=self.term_code, width=10)
        code_entry.pack(side=LEFT, padx=2)
        ttk.Button(bar, text="Auto", width=5, command=self._term_auto_code).pack(side=LEFT, padx=2)
        ttk.Label(bar, text="Title").pack(side=LEFT, padx=(8, 0))
        ttk.Entry(bar, textvariable=self.term_name, width=28).pack(side=LEFT, padx=2)
        self.term_start = tk.StringVar()
        self.term_end = tk.StringVar()
        ttk.Entry(bar, textvariable=self.term_start, width=11).pack(side=LEFT, padx=2)
        ttk.Entry(bar, textvariable=self.term_end, width=11).pack(side=LEFT, padx=2)
        ttk.Button(bar, text="Add Term", bootstyle=SUCCESS, command=self._add_term).pack(side=LEFT, padx=4)
        ttk.Button(bar, text="Set Current", bootstyle="info", command=self._set_current_term).pack(side=LEFT, padx=2)
        ttk.Button(bar, text=self.t("delete"), bootstyle="danger-outline", command=self._del_term).pack(side=LEFT, padx=2)

        def on_code_change(*_a):
            code = self.term_code.get().strip()
            if code.isdigit() and len(code) >= 5:
                self.term_name.set(term_code_label(code))
        self.term_code.trace_add("write", on_code_change)

        cols = ("id", "code", "name", "start", "end", "current")
        self.term_tree = ttk.Treeview(frame, columns=cols, show="headings", height=12)
        for c in cols:
            self.term_tree.heading(c, text=c, anchor=CENTER)
            self.term_tree.column(c, width=100, anchor=CENTER)
        self._enable_tree_sort(self.term_tree, cols, {c: c for c in cols})
        self.term_tree.pack(fill=BOTH, expand=YES, pady=8)
        ttk.Label(
            frame,
            text="Code pattern: YYYSS  e.g. 40502 = 1405 · Spring (Bahman). Auto detects from system date (editable).",
            bootstyle="secondary",
        ).pack(anchor=W)
        self._refresh_terms()

    def _term_auto_code(self) -> None:
        from app.utils.term_codes import default_term_code, default_term_title, term_code_label
        code = default_term_code()
        self.term_code.set(code)
        self.term_name.set(default_term_title())

    def _refresh_terms(self) -> None:
        if not hasattr(self, "term_tree"):
            return
        for i in self.term_tree.get_children():
            self.term_tree.delete(i)
        for r in self.db.list_terms():
            # name field may store "40502 · label" or plain; show code prefix if present
            name = r.get("name") or ""
            code = name.split("·")[0].strip() if "·" in name else (name[:5] if name[:5].isdigit() else "")
            self.term_tree.insert(
                "", END,
                values=(
                    r["id"], code, name,
                    r.get("start_date") or "", r.get("end_date") or "",
                    "Yes" if r.get("is_current") else "",
                ),
            )

    def _add_term(self) -> None:
        code = (self.term_code.get() if hasattr(self, "term_code") else "").strip()
        name = self.term_name.get().strip() or term_code_label(code)
        if code and code not in name:
            name = term_code_label(code) if not name else name
        if not name:
            return
        try:
            self.db.add_term(name, self.term_start.get().strip(), self.term_end.get().strip(), is_current=False, actor=self.user["username"])
            self._term_auto_code()
            self.term_start.set("")
            self.term_end.set("")
            self._refresh_terms()
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def _set_current_term(self) -> None:
        sel = self.term_tree.selection()
        if not sel:
            return
        tid = int(self.term_tree.item(sel[0])["values"][0])
        self.db.set_current_term(tid, actor=self.user["username"])
        self._refresh_terms()

    def _del_term(self) -> None:
        sel = self.term_tree.selection()
        if not sel:
            return
        tid = int(self.term_tree.item(sel[0])["values"][0])
        if messagebox.askyesno(self.t("warning"), "Delete term?"):
            self.db.delete_term(tid, actor=self.user["username"])
            self._refresh_terms()

    def _tab_history(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('history')}  ")

        filt = ttk.Frame(frame)
        filt.pack(fill=X, pady=4)
        ttk.Label(filt, text=self.t("search")).pack(side=LEFT)
        self.hist_query = tk.StringVar()
        ttk.Entry(filt, textvariable=self.hist_query, width=22).pack(side=LEFT, padx=4)
        ttk.Button(filt, text=self.t("refresh"), command=self._refresh_history).pack(side=LEFT, padx=4)

        if self._has(PERM["export"]):
            ttk.Button(filt, text=self.t("export_excel"), bootstyle=SUCCESS, command=lambda: self._do_export("Excel")).pack(side=RIGHT, padx=2)
            ttk.Button(filt, text=self.t("export_html"), bootstyle="info-outline", command=lambda: self._do_export("HTML")).pack(side=RIGHT, padx=2)
            ttk.Button(filt, text="PDF", bootstyle="secondary", command=lambda: self._do_export("PDF")).pack(side=RIGHT, padx=2)

        cols = ("date", "student_id", "name", "class", "status", "by")
        self.hist_tree = ttk.Treeview(frame, columns=cols, show="headings", height=18, bootstyle="info")
        for c, h in zip(cols, [self.t("date"), self.t("student_id"), self.t("name"), self.t("class_group"), self.t("status"), "By"]):
            self.hist_tree.heading(c, text=h, anchor=CENTER)
            self.hist_tree.column(c, width=110, anchor=CENTER)
        self.hist_tree.pack(fill=BOTH, expand=YES, pady=6)
        self._hist_records: List[Dict] = []
        self._refresh_history()

    def _refresh_history(self) -> None:
        for i in self.hist_tree.get_children():
            self.hist_tree.delete(i)
        allowed = self._allowed_class_ids()
        q = self.hist_query.get()
        if allowed is None:
            self._hist_records = self.db.list_attendance(query=q)
        elif not allowed:
            self._hist_records = []
        else:
            self._hist_records = []
            for cid in allowed:
                self._hist_records.extend(self.db.list_attendance(class_id=cid, query=q))
        for r in self._hist_records:
            cname = localize_subject(r.get("class_name") or "", self.settings.get("language", "English"))
            self.hist_tree.insert("", END, values=(
                r.get("session_date"),
                r.get("student_code") or "",
                r.get("student_name") or "",
                cname,
                r.get("status"),
                r.get("marked_by") or "",
            ))

    def _do_export(self, fmt: str) -> None:
        if not self._hist_records:
            messagebox.showwarning(self.t("warning"), self.t("no_records"))
            return
        try:
            logo = Path(__file__).resolve().parents[2] / "assets" / "app_icon.png"
            path = self.export_svc.export(
                self._hist_records,
                fmt=fmt,
                school_name=self.settings.get("school_name") or "Attendance Management System",
                logo_path=logo if logo.exists() else None,
            )
            messagebox.showinfo(self.t("success"), str(path))
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    # ═══════════════════════ SETTINGS ════════════════════════════
    def _tab_settings(self) -> None:
        frame = ttk.Frame(self.nb, padding=20)
        self.nb.add(frame, text=f"  {self.t('settings')}  ")

        ttk.Label(frame, text=self.t("language") + " (personal)").grid(row=0, column=0, sticky=W, pady=6)
        self.set_lang = tk.StringVar(value=self.settings.get("language", "English"))
        ttk.Combobox(frame, textvariable=self.set_lang, values=list(SUPPORTED_LANGUAGES), state="readonly", width=20).grid(row=0, column=1, sticky=W, pady=6)

        row_base = 1
        if self._has(PERM["manage_users"]):
            ttk.Label(frame, text="Login language (all users)").grid(row=1, column=0, sticky=W, pady=6)
            self.set_login_lang = tk.StringVar(value=self.settings.get("login_language", "English"))
            ttk.Combobox(frame, textvariable=self.set_login_lang, values=list(SUPPORTED_LANGUAGES), state="readonly", width=20).grid(row=1, column=1, sticky=W, pady=6)
            row_base = 2

        ttk.Label(frame, text=self.t("theme")).grid(row=row_base, column=0, sticky=W, pady=6)
        self.set_theme = tk.StringVar(value=self.settings.get("theme", "cosmo"))
        ttk.Combobox(frame, textvariable=self.set_theme, values=list(SUPPORTED_THEMES), state="readonly", width=20).grid(row=row_base, column=1, sticky=W, pady=6)

        ttk.Label(frame, text=self.t("output_format")).grid(row=row_base+1, column=0, sticky=W, pady=6)
        self.set_fmt = tk.StringVar(value=self.settings.get("output_format", "Excel"))
        ttk.Combobox(frame, textvariable=self.set_fmt, values=["Excel", "HTML", "PDF"], state="readonly", width=20).grid(row=row_base+1, column=1, sticky=W, pady=6)

        self.set_fs = tk.BooleanVar(value=self.settings.get("fullscreen") == "True")
        ttk.Checkbutton(frame, text=self.t("fullscreen"), variable=self.set_fs).grid(row=row_base+2, column=0, columnspan=2, sticky=W, pady=6)

        ttk.Button(frame, text=self.t("save_settings"), bootstyle=SUCCESS, command=self._save_settings).grid(row=row_base+3, column=0, columnspan=2, pady=12)

        ttk.Separator(frame).grid(row=row_base+4, column=0, columnspan=2, sticky=EW, pady=10)
        ttk.Label(frame, text=self.t("change_password"), font=("Segoe UI", 11, "bold")).grid(row=row_base+5, column=0, columnspan=2, sticky=W)
        self.old_pw = tk.StringVar()
        self.new_pw = tk.StringVar()
        ttk.Label(frame, text=self.t("old_password")).grid(row=row_base+6, column=0, sticky=W, pady=4)
        ttk.Entry(frame, textvariable=self.old_pw, show="•", width=22).grid(row=row_base+6, column=1, sticky=W)
        ttk.Label(frame, text=self.t("new_password")).grid(row=row_base+7, column=0, sticky=W, pady=4)
        ttk.Entry(frame, textvariable=self.new_pw, show="•", width=22).grid(row=row_base+7, column=1, sticky=W)
        ttk.Button(frame, text=self.t("change_password"), bootstyle="warning-outline", command=self._change_pw).grid(row=row_base+8, column=0, columnspan=2, pady=8)

        if self._has(PERM["backup"]):
            ttk.Separator(frame).grid(row=10, column=0, columnspan=2, sticky=EW, pady=10)
            ttk.Button(frame, text=self.t("backup") + " / Export DB", bootstyle="info", command=self._do_backup).grid(row=11, column=0, columnspan=2, pady=4)
            ttk.Button(frame, text="Import / Restore DB", bootstyle="info-outline", command=self._do_restore).grid(row=12, column=0, columnspan=2, pady=4)
            ttk.Button(frame, text="Wipe all data (keep admin)", bootstyle="danger-outline", command=self._do_wipe).grid(row=13, column=0, columnspan=2, pady=4)
            ttk.Button(frame, text="Seed random demo data", bootstyle="warning", command=self._seed_random_data).grid(row=16, column=0, columnspan=2, pady=6)
            ttk.Button(frame, text="Undo last seed", bootstyle="secondary-outline", command=self._undo_last_seed).grid(row=17, column=0, columnspan=2, pady=4)

        # Attendance rules (admin)
        if self._has(PERM["manage_users"]):
            ttk.Separator(frame).grid(row=18, column=0, columnspan=2, sticky=EW, pady=10)
            ttk.Label(frame, text="Attendance rules", font=("Segoe UI", 11, "bold")).grid(row=19, column=0, columnspan=2, sticky=W)
            self.rule_absent = tk.StringVar(value=str(self.settings.get("rule_absent_warn", "3")))
            self.rule_late_min = tk.StringVar(value=str(self.settings.get("rule_late_minutes", "10")))
            self.rule_lock_tries = tk.StringVar(value=str(self.settings.get("rule_lock_tries", "5")))
            ttk.Label(frame, text="Warn after N absences").grid(row=20, column=0, sticky=W, pady=3)
            ttk.Entry(frame, textvariable=self.rule_absent, width=8).grid(row=20, column=1, sticky=W)
            ttk.Label(frame, text="Late after minutes").grid(row=21, column=0, sticky=W, pady=3)
            ttk.Entry(frame, textvariable=self.rule_late_min, width=8).grid(row=21, column=1, sticky=W)
            ttk.Label(frame, text="Lock after failed logins").grid(row=22, column=0, sticky=W, pady=3)
            ttk.Entry(frame, textvariable=self.rule_lock_tries, width=8).grid(row=22, column=1, sticky=W)

        if self._has(PERM["delete_data"]):
            ttk.Separator(frame).grid(row=14, column=0, columnspan=2, sticky=EW, pady=10)
            ttk.Button(
                frame, text=self.t("delete_all_data"), bootstyle="danger",
                command=self._delete_all_data,
            ).grid(row=15, column=0, columnspan=2, pady=6)

    def _save_settings(self) -> None:
        personal_lang = self.set_lang.get()
        personal_theme = self.set_theme.get()
        self.settings["language"] = personal_lang
        self.settings["theme"] = personal_theme
        self.settings["output_format"] = self.set_fmt.get()
        self.settings["fullscreen"] = "True" if self.set_fs.get() else "False"
        global_settings = {
            "login_language": self.settings.get("login_language", "English"),
            "output_format": self.settings["output_format"],
            "fullscreen": self.settings["fullscreen"],
            "bg_color": self.settings.get("bg_color", "#f8fafc"),
            "date_format": self.settings.get("date_format", "gregorian"),
            "auto_refresh_sec": self.settings.get("auto_refresh_sec", "10"),
            "late_grace_minutes": self.settings.get("late_grace_minutes", "10"),
            "notifications": self.settings.get("notifications", "True"),
            "rule_absent_warn": getattr(self, "rule_absent", tk.StringVar(value="3")).get() if hasattr(self, "rule_absent") else self.settings.get("rule_absent_warn", "3"),
            "rule_late_minutes": getattr(self, "rule_late_min", tk.StringVar(value="10")).get() if hasattr(self, "rule_late_min") else self.settings.get("rule_late_minutes", "10"),
            "rule_lock_tries": getattr(self, "rule_lock_tries", tk.StringVar(value="5")).get() if hasattr(self, "rule_lock_tries") else self.settings.get("rule_lock_tries", "5"),
        }
        if self._has(PERM["manage_users"]) and hasattr(self, "set_login_lang"):
            global_settings["login_language"] = self.set_login_lang.get()
            self.settings["login_language"] = self.set_login_lang.get()
        self.db.save_settings(global_settings)
        if self.user.get("role") != "guest" and self.user.get("username"):
            self.db.set_user_language(self.user["username"], personal_lang)
            self.db.set_user_theme(self.user["username"], personal_theme)
        self.t.set_language(personal_lang)
        if self.set_fs.get():
            self.root.attributes("-fullscreen", True)
        else:
            self.root.attributes("-fullscreen", False)
        messagebox.showinfo(
            self.t("success"),
            self.t("settings_saved") + "\n(Re-login to fully apply theme)",
        )

    def _change_pw(self) -> None:
        if self.user["role"] == "guest":
            return
        ok = self.db.change_password(self.user["username"], self.old_pw.get(), self.new_pw.get())
        if ok:
            messagebox.showinfo(self.t("success"), self.t("password_changed"))
            self.old_pw.set("")
            self.new_pw.set("")
        else:
            messagebox.showerror(self.t("error"), self.t("password_error"))

    def _delete_all_data(self) -> None:
        if messagebox.askyesno(self.t("warning"), self.t("confirm_delete_all")):
            self.db.delete_all_attendance()
            messagebox.showinfo(self.t("success"), self.t("data_deleted"))
            if hasattr(self, "hist_tree"):
                self._refresh_history()

    # ═══════════════════════ USERS (admin) ═══════════════════════
    def _tab_users_head(self) -> None:
        """Head: list department teachers and assign classes only."""
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('users')}  ")
        cols = ("id", "username", "full_name", "role")
        self.usr_tree = ttk.Treeview(frame, columns=cols, show="headings", height=12, bootstyle="info")
        for c in cols:
            self.usr_tree.heading(c, text=c, anchor=CENTER)
            self.usr_tree.column(c, width=130, anchor=CENTER)
        self.usr_tree.pack(fill=BOTH, expand=YES)
        act = ttk.Frame(frame)
        act.pack(fill=X, pady=8)
        ttk.Button(act, text="Assign Classes", bootstyle="info", command=self._assign_classes_dialog).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("refresh"), command=self._refresh_users_head).pack(side=RIGHT)
        self._refresh_users_head()

    def _refresh_users_head(self) -> None:
        for i in self.usr_tree.get_children():
            self.usr_tree.delete(i)
        dept = self.user.get("department_id")
        users = self.db.list_users_in_department(dept) if dept else []
        for u in users:
            if u.get("role") not in ("professor", "head", "assistant"):
                continue
            self.usr_tree.insert("", END, values=(u["id"], u["username"], u["full_name"], u["role"]))

    def _tab_users(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('users')}  ")

        cols = ("id", "username", "full_name", "role", "department", "classes", "students", "status", "created_at")
        self.usr_tree = ttk.Treeview(frame, columns=cols, show="headings", height=12, bootstyle="info")
        _uh = ["ID", self.t("username"), self.t("full_name"), self.t("role"), "Department", "Classes", "Students", "Status", "Created"]
        for c, h in zip(cols, _uh):
            self.usr_tree.heading(c, text=h, anchor=CENTER)
            self.usr_tree.column(c, width=90, anchor=CENTER)
        self._enable_tree_sort(self.usr_tree, cols, dict(zip(cols, _uh)))
        self.usr_tree.pack(fill=BOTH, expand=YES)

        act = ttk.Frame(frame)
        act.pack(fill=X, pady=8)
        ttk.Button(act, text=self.t("add_user"), bootstyle=SUCCESS, command=self._add_user_dialog).pack(side=LEFT, padx=2)
        ttk.Button(act, text="Import Professors…", bootstyle="info-outline", command=self._import_professors).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("lock_user"), bootstyle="warning", command=lambda: self._toggle_lock(True)).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("unlock_user"), bootstyle="info-outline", command=lambda: self._toggle_lock(False)).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("reset_password"), command=self._reset_user_pw).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("user_history"), command=self._user_activity).pack(side=LEFT, padx=2)
        ttk.Button(act, text="Assign Classes", bootstyle="info-outline", command=self._assign_classes_dialog).pack(side=LEFT, padx=2)
        ttk.Button(act, text="Assign Department", bootstyle="info-outline", command=self._assign_department_dialog).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("delete"), bootstyle="danger-outline", command=self._delete_selected_user).pack(side=LEFT, padx=2)
        ttk.Button(act, text=self.t("refresh"), command=self._refresh_users).pack(side=RIGHT)
        self._refresh_users()

    def _refresh_users(self) -> None:
        for i in self.usr_tree.get_children():
            self.usr_tree.delete(i)
        users = self.db.list_users()
        # Head should not reach here (no manage_users). Admin sees all.
        lang = self.settings.get("language", "English")
        dept_map = {d["id"]: d["name"] for d in self.db.list_departments()}
        workload = {}
        try:
            for w in self.db.professor_workload():
                workload[w.get("username")] = w
        except Exception:
            pass
        for u in users:
            status = self.t("locked") if u.get("is_locked") else self.t("active")
            dname = dept_map.get(u.get("department_id"), "—")
            dname = localize_department(dname, lang) if dname != "—" else "—"
            w = workload.get(u.get("username"), {})
            self.usr_tree.insert(
                "",
                END,
                values=(
                    u["id"], u["username"], u["full_name"], u["role"], dname,
                    w.get("class_count", "—") if u.get("role") in ("professor", "assistant", "head") else "—",
                    w.get("student_count", "—") if u.get("role") in ("professor", "assistant", "head") else "—",
                    status, u["created_at"],
                ),
            )

    def _selected_user_id(self) -> Optional[int]:
        sel = self.usr_tree.selection()
        if not sel:
            return None
        return int(self.usr_tree.item(sel[0])["values"][0])


    def _import_professors(self) -> None:
        """Import professors: one per line → username,full_name  OR full_name only."""
        from tkinter import filedialog
        dlg = ttk.Toplevel(self.root)
        dlg.title("Import Professors")
        dlg.geometry("520x420")
        dlg.minsize(480, 380)
        dlg.transient(self.root)
        dlg.grab_set()
        f = ttk.Frame(dlg, padding=12)
        f.pack(fill=BOTH, expand=YES)
        ttk.Label(f, text="Lines: username,Full Name  OR  Full Name (username auto)").pack(anchor=W)
        txt = tk.Text(f, height=14)
        txt.pack(fill=BOTH, expand=YES, pady=6)

        def load_file():
            path = filedialog.askopenfilename(filetypes=[("Text/CSV", "*.txt *.csv"), ("All", "*.*")])
            if not path:
                return
            try:
                txt.delete("1.0", END)
                txt.insert("1.0", Path(path).read_text(encoding="utf-8"))
            except Exception as e:
                messagebox.showerror(self.t("error"), str(e))

        def do_import():
            n = 0
            for line in txt.get("1.0", END).splitlines():
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.replace("\\t", ",").split(",")]
                if len(parts) >= 2:
                    uname, full = parts[0].lower(), parts[1]
                else:
                    full = parts[0]
                    uname = "".join(ch for ch in full.lower().replace(" ", ".") if ch.isalnum() or ch == ".")[:20]
                if not uname or not full:
                    continue
                ok, _msg = self.db.create_user(uname, "prof123", full, "professor", actor=self.user["username"])
                if ok:
                    n += 1
            messagebox.showinfo(self.t("success"), f"Imported professors: {n}\\nDefault password: prof123")
            dlg.destroy()
            self._refresh_users()

        btn = ttk.Frame(f)
        btn.pack(fill=X, pady=6)
        ttk.Button(btn, text="Load file…", bootstyle="info-outline", command=load_file).pack(side=LEFT, padx=4)
        ttk.Button(btn, text=self.t("save"), bootstyle=SUCCESS, command=do_import).pack(side=LEFT, padx=4)

    def _add_user_dialog(self) -> None:
        dlg = ttk.Toplevel(self.root)
        dlg.title(self.t("add_user"))
        dlg.geometry("460x520")
        dlg.minsize(420, 480)
        dlg.transient(self.root)
        dlg.grab_set()
        # Bottom bar first so Save is always visible
        btn_bar = ttk.Frame(dlg, padding=(16, 8))
        btn_bar.pack(side=BOTTOM, fill=X)
        f = ttk.Frame(dlg, padding=16)
        f.pack(fill=BOTH, expand=YES)
        uv, pv, nv, rv = tk.StringVar(), tk.StringVar(), tk.StringVar(), tk.StringVar(value="professor")
        entries = {}
        for label, var, ph in [
            (self.t("full_name"), nv, "Type full name here"),
            (self.t("username"), uv, "Type username here"),
            (self.t("password"), pv, "Type password here"),
        ]:
            ttk.Label(f, text=label).pack(anchor=W)
            e = ttk.Entry(f, textvariable=var, show="•" if var is pv else None)
            e.pack(fill=X, pady=4)
            add_placeholder(e, ph)
            entries[id(var)] = e
        ttk.Label(f, text=self.t("role")).pack(anchor=W, pady=(8, 0))
        ttk.Combobox(f, textvariable=rv, values=[r for r in ALL_ROLES if r not in ("guest", "student")], state="readonly").pack(fill=X, pady=4)
        depts = self.db.list_departments()
        dept_map = {"—": None}
        dept_map.update({f"{d['id']}: {d['name']}": d["id"] for d in depts})
        dv = tk.StringVar(value="—")
        ttk.Label(f, text="Department").pack(anchor=W, pady=(8, 0))
        ttk.Combobox(f, textvariable=dv, values=list(dept_map.keys()), state="readonly").pack(fill=X, pady=4)
        def save():
            def clean(s):
                s = (s or "").strip()
                return "" if s.startswith("Type ") else s
            ok, msg = self.db.create_user(
                clean(uv.get()), clean(pv.get()), clean(nv.get()), rv.get(),
                actor=self.user["username"],
                department_id=dept_map.get(dv.get()),
            )
            if ok:
                messagebox.showinfo(self.t("success"), self.t(msg))
                dlg.destroy()
                self._refresh_users()
            else:
                messagebox.showerror(self.t("error"), self.t(msg) if msg in ("fields_required", "username_taken") else msg)
        ttk.Button(btn_bar, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(side=RIGHT, padx=4)
        ttk.Button(btn_bar, text=self.t("cancel") if hasattr(self, "t") else "Cancel", bootstyle="secondary-outline", command=dlg.destroy).pack(side=RIGHT, padx=4)

    def _toggle_lock(self, lock: bool) -> None:
        uid = self._selected_user_id()
        if not uid:
            return
        # prevent locking yourself
        me = self.db.list_users()
        for u in me:
            if u["id"] == uid and u["username"] == self.user["username"]:
                messagebox.showwarning(self.t("warning"), "Cannot lock your own account")
                return
        self.db.set_user_locked(uid, lock, actor=self.user["username"])
        self._refresh_users()

    def _reset_user_pw(self) -> None:
        uid = self._selected_user_id()
        if not uid:
            return
        new_pw = simpledialog.askstring(self.t("reset_password"), self.t("new_password"), show="*")
        if not new_pw:
            return
        self.db.reset_user_password(uid, new_pw, actor=self.user["username"])
        messagebox.showinfo(self.t("success"), self.t("new_password_set"))

    def _delete_selected_user(self) -> None:
        uid = self._selected_user_id()
        if not uid:
            return
        for u in self.db.list_users():
            if u["id"] == uid and u["username"] == self.user["username"]:
                messagebox.showwarning(self.t("warning"), "Cannot delete your own account")
                return
        if messagebox.askyesno(self.t("warning"), self.t("delete") + "?"):
            self.db.delete_user(uid, actor=self.user["username"])
            self._refresh_users()

    def _user_activity(self) -> None:
        uid = self._selected_user_id()
        if not uid:
            messagebox.showwarning(self.t("warning"), "Select a user first")
            return
        uname = None
        for u in self.db.list_users():
            if int(u["id"]) == int(uid):
                uname = u["username"]
                break
        if not uname:
            return
        # All audit rows where this user is the actor
        logs = self.db.list_audit(limit=300, actor=uname)
        # Also include rows mentioning username in detail/entity_id
        if not logs:
            all_logs = self.db.list_audit(limit=500)
            logs = [
                r for r in all_logs
                if (r.get("actor") or "").lower() == uname.lower()
                or uname.lower() in (r.get("detail") or "").lower()
                or uname.lower() in (r.get("entity_id") or "").lower()
            ]
        dlg = ttk.Toplevel(self.root)
        dlg.title(f"{self.t('user_history')} — {uname}")
        dlg.geometry("700x420")
        cols = ("time", "actor", "action", "entity", "detail")
        tree = ttk.Treeview(dlg, columns=cols, show="headings", height=16)
        for c in cols:
            tree.heading(c, text=c, anchor=CENTER)
            tree.column(c, width=120, anchor=CENTER)
        tree.pack(fill=BOTH, expand=YES, padx=8, pady=8)
        if not logs:
            tree.insert("", END, values=("", "", "No activity recorded yet", "", ""))
        for r in logs:
            tree.insert(
                "",
                END,
                values=(
                    r.get("created_at"),
                    r.get("actor"),
                    r.get("action"),
                    r.get("entity"),
                    r.get("detail"),
                ),
            )


    def _assign_department_dialog(self) -> None:
        uid = self._selected_user_id()
        if not uid:
            messagebox.showwarning(self.t("warning"), "Select a user first")
            return
        user = None
        for u in self.db.list_users():
            if int(u["id"]) == int(uid):
                user = u
                break
        if not user:
            return
        dlg = ttk.Toplevel(self.root)
        dlg.title(f"Assign Department — {user['username']}")
        dlg.geometry("420x280")
        dlg.minsize(380, 240)
        dlg.transient(self.root)
        dlg.grab_set()
        btn_bar = ttk.Frame(dlg, padding=(12, 8))
        btn_bar.pack(side=BOTTOM, fill=X)
        f = ttk.Frame(dlg, padding=12)
        f.pack(fill=BOTH, expand=YES)
        depts = self.db.list_departments()
        dmap = {"— None —": None}
        dmap.update({f"{d['id']}: {d['name']}": d["id"] for d in depts})
        var = tk.StringVar(value="— None —")
        if user.get("department_id"):
            for k, v in dmap.items():
                if v == user["department_id"]:
                    var.set(k)
                    break
        ttk.Label(f, text="Department").pack(anchor=W)
        ttk.Combobox(f, textvariable=var, values=list(dmap.keys()), state="readonly").pack(fill=X, pady=8)

        def save():
            self.db.set_user_department(user["id"], dmap.get(var.get()), actor=self.user["username"])
            messagebox.showinfo(self.t("success"), "Department updated")
            dlg.destroy()
            self._refresh_users()

        ttk.Button(btn_bar, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(side=RIGHT, padx=4)
        ttk.Button(btn_bar, text="Cancel", bootstyle="secondary-outline", command=dlg.destroy).pack(side=RIGHT, padx=4)

    def _assign_classes_dialog(self) -> None:
        uid = self._selected_user_id()
        if not uid:
            messagebox.showwarning(self.t("warning"), "Select a user first")
            return
        user = None
        for u in self.db.list_users():
            if int(u["id"]) == int(uid):
                user = u
                break
        if not user:
            return
        if user["role"] not in ("professor", "head", "assistant"):
            messagebox.showinfo(self.t("info"), "Assign classes only for professor/head roles")
            return

        dlg = ttk.Toplevel(self.root)
        dlg.title(f"Assign Classes — {user['username']}")
        dlg.geometry("480x520")
        dlg.minsize(440, 480)
        dlg.transient(self.root)
        dlg.grab_set()
        f = ttk.Frame(dlg, padding=12)
        f.pack(fill=BOTH, expand=YES)
        ttk.Label(f, text="Select classes this teacher can access:").pack(anchor=W)
        assigned = set(self.db.list_teacher_class_ids(user["username"]))
        vars_map = {}
        box = ttk.Frame(f)
        box.pack(fill=BOTH, expand=YES, pady=8)
        allowed = self._allowed_class_ids()
        # Head: only same department professors
        if self.user.get("role") == "head":
            if user.get("department_id") != self.user.get("department_id"):
                messagebox.showerror(self.t("error"), "This teacher is outside your department.")
                dlg.destroy()
                return
        for c in self.db.list_classes():
            if allowed is not None and c["id"] not in allowed:
                continue
            var = tk.BooleanVar(value=c["id"] in assigned)
            vars_map[c["id"]] = var
            label = localize_subject(c["name"], self.settings.get("language", "English"))
            ttk.Checkbutton(box, text=f"{c['code'] or c['id']} — {label}", variable=var).pack(anchor=W)

        def save():
            ids = [cid for cid, var in vars_map.items() if var.get()]
            self.db.set_teacher_classes(user["username"], ids, actor=self.user["username"])
            messagebox.showinfo(self.t("success"), f"Assigned {len(ids)} class(es)")
            dlg.destroy()

        ttk.Button(f, text=self.t("save"), bootstyle=SUCCESS, command=save).pack(pady=8)

    def _tab_audit(self) -> None:
        frame = ttk.Frame(self.nb, padding=12)
        self.nb.add(frame, text=f"  {self.t('audit_log')}  ")
        filt = ttk.Frame(frame)
        filt.pack(fill=X, pady=(0, 6))
        self.audit_filter = tk.StringVar()
        ttk.Entry(filt, textvariable=self.audit_filter, width=28).pack(side=LEFT)
        ttk.Button(filt, text=self.t("search"), command=self._refresh_audit).pack(side=LEFT, padx=4)
        cols = ("id", "time", "actor", "action", "entity", "detail")
        self.audit_tree = ttk.Treeview(frame, columns=cols, show="headings", height=16, bootstyle="info")
        for c in cols:
            self.audit_tree.heading(c, text=c, anchor=CENTER)
            self.audit_tree.column(c, width=120, anchor=CENTER)
        self.audit_tree.pack(fill=BOTH, expand=YES)
        ttk.Button(frame, text=self.t("refresh"), command=self._refresh_audit).pack(pady=6)
        self._refresh_audit()

    def _refresh_audit(self) -> None:
        for i in self.audit_tree.get_children():
            self.audit_tree.delete(i)
        q = ""
        if hasattr(self, "audit_filter"):
            q = (self.audit_filter.get() or "").strip().lower()
        logs = self.db.list_audit(limit=400)
        if q:
            logs = [
                r for r in logs
                if q in (r.get("actor") or "").lower()
                or q in (r.get("action") or "").lower()
                or q in (r.get("entity") or "").lower()
                or q in (r.get("detail") or "").lower()
            ]
        for r in logs:
            self.audit_tree.insert(
                "",
                END,
                values=(
                    r.get("created_at"),
                    r.get("actor"),
                    r.get("action"),
                    r.get("entity"),
                    r.get("detail"),
                ),
            )


    def _seed_random_data(self) -> None:
        """Admin-only: append random multi-role users + depts/classes/students. Snapshot for Undo."""
        import random
        import json
        import shutil
        from app.utils.names_dict import NAMES_EN
        from app.utils.departments_dict import DEPTS_EN
        if not messagebox.askyesno(self.t("warning"), "Add random demo data? (You can Undo once afterwards)"):
            return
        # Snapshot DB for undo
        try:
            from app.utils.config import DB_PATH, BACKUP_DIR
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            snap = BACKUP_DIR / "pre_seed_snapshot.db"
            shutil.copy2(DB_PATH, snap)
            self._seed_snapshot_path = str(snap)
        except Exception as e:
            print("snapshot failed", e)

        actor = self.user["username"]
        n_dept = random.randint(5, 15)
        n_class = random.randint(15, 45)
        n_users = random.randint(20, 40)
        n_stu = random.randint(80, 160)

        existing_d = {d["name"].lower() for d in self.db.list_departments()}
        dept_ids = [d["id"] for d in self.db.list_departments()]
        created_d = 0
        for _ in range(n_dept):
            name = random.choice(DEPTS_EN)
            if name.lower() in existing_d:
                name = f"{name} {random.randint(2, 99)}"
            try:
                did = self.db.add_department(name, actor=actor)
                dept_ids.append(did)
                existing_d.add(name.lower())
                created_d += 1
            except Exception:
                pass
        if not dept_ids:
            dept_ids = [None]

        _SUBS = [
            "Mathematics", "Physics", "Chemistry", "Programming", "Database Systems",
            "English", "History", "Art", "Algorithms", "Operating Systems",
            "Computer Networks", "Linear Algebra", "Statistics", "Biology",
            "Economics", "Accounting", "Psychology", "Philosophy",
        ]
        created_c = 0
        class_ids = [c["id"] for c in self.db.list_classes()]
        for _ in range(n_class):
            try:
                name = f"{random.choice(_SUBS)} {random.randint(1, 8)}"
                cid = self.db.add_class(
                    name,
                    actor=actor,
                    department_id=random.choice([d for d in dept_ids if d]) if any(d for d in dept_ids if d) else None,
                )
                class_ids.append(cid)
                created_c += 1
            except Exception:
                pass
        if not class_ids:
            class_ids = [None]

        roles_pool = (
            ["professor"] * 10
            + ["assistant"] * 5
            + ["head"] * 2
            + ["viewer"] * 3
        )
        last_names = [
            "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
            "Davis", "Hosseini", "Karimi", "Ahmadi", "Mohammadi", "Lee", "Kim",
            "Wilson", "Taylor", "Anderson", "Thomas", "Jackson", "White",
        ]
        created_u = {"professor": 0, "assistant": 0, "head": 0, "viewer": 0}
        for i in range(n_users):
            role = random.choice(roles_pool)
            fn = random.choice(NAMES_EN)
            ln = random.choice(last_names)
            full = f"{fn} {ln}"
            uname = f"{fn.lower()}{random.randint(10, 999)}"
            dept = random.choice([d for d in dept_ids if d]) if any(d for d in dept_ids if d) else None
            # head needs department
            if role == "head" and not dept:
                continue
            ok, _ = self.db.create_user(
                uname, "demo123", full, role,
                actor=actor,
                department_id=dept if role in ("head", "professor", "assistant") else None,
            )
            if not ok:
                continue
            created_u[role] = created_u.get(role, 0) + 1
            if role in ("professor", "assistant", "head") and class_ids and class_ids[0] is not None:
                # assign random classes (prefer same dept when possible)
                k = random.randint(1, min(3, len(class_ids)))
                picks = random.sample(class_ids, k=k)
                try:
                    self.db.set_teacher_classes(uname, picks, actor=actor)
                except Exception:
                    pass

        created_s = 0
        lines_by_class = {}
        for _ in range(n_stu):
            fn = random.choice(NAMES_EN)
            ln = random.choice(last_names)
            full = f"{fn} {ln}"
            sid = str(random.randint(10000, 99999))
            cid = random.choice(class_ids) if class_ids else None
            lines_by_class.setdefault(cid, []).append(f"{sid},{full}")
        for cid, lines in lines_by_class.items():
            try:
                created_s += self.db.bulk_import_students(lines, cid, actor=actor)
            except Exception:
                pass

        msg = (
            f"Random data added:\n"
            f"Departments +{created_d}\nClasses +{created_c}\n"
            f"Users: prof={created_u.get('professor',0)}, asst={created_u.get('assistant',0)}, "
            f"head={created_u.get('head',0)}, viewer={created_u.get('viewer',0)}\n"
            f"Students +{created_s}\nDefault password: demo123\n"
            f"Use 'Undo last seed' in Settings if needed."
        )
        messagebox.showinfo(self.t("success"), msg)
        try:
            self._global_refresh()
        except Exception:
            pass

    def _undo_last_seed(self) -> None:
        """Restore DB from pre-seed snapshot if available."""
        import shutil
        from app.utils.config import DB_PATH, BACKUP_DIR
        snap = Path(getattr(self, "_seed_snapshot_path", "") or (BACKUP_DIR / "pre_seed_snapshot.db"))
        if not snap.exists():
            messagebox.showwarning(self.t("warning"), "No seed snapshot found")
            return
        if not messagebox.askyesno(self.t("warning"), "Restore database to state before last Seed?"):
            return
        try:
            # close is hard; copy over path — user should restart
            shutil.copy2(snap, DB_PATH)
            messagebox.showinfo(self.t("success"), "Restored. Please restart the application.")
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def _do_backup(self) -> None:
        try:
            path = self.db.backup_db(actor=self.user["username"])
            messagebox.showinfo(self.t("success"), f"{self.t('backup_done')}\n{path}")
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def _do_export_json(self) -> None:
        from tkinter import filedialog
        import json
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
            initialfile="ams_sync.json",
        )
        if not path:
            return
        try:
            data = self.db.export_json_bundle()
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            messagebox.showinfo(self.t("success"), f"Exported:\n{path}")
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def _do_import_json(self) -> None:
        from tkinter import filedialog
        import json
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        if not messagebox.askyesno(self.t("warning"), "Import JSON sync data (merge)?"):
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            self.db.import_json_bundle(data, actor=self.user["username"], merge=True)
            messagebox.showinfo(self.t("success"), "Import done. Refresh tabs or re-login.")
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def _do_restore(self) -> None:
        from tkinter import filedialog
        path = filedialog.askopenfilename(filetypes=[("SQLite DB", "*.db"), ("All", "*.*")])
        if not path:
            return
        if not messagebox.askyesno(self.t("warning"), "Restore will replace current database. Continue?"):
            return
        try:
            self.db.restore_db(path, actor=self.user["username"])
            messagebox.showinfo(self.t("success"), "Restored. Please restart the application.")
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def _do_wipe(self) -> None:
        if not messagebox.askyesno(self.t("warning"), "Delete ALL classes, students, attendance? Admin accounts will be kept."):
            return
        if not messagebox.askyesno(self.t("warning"), "This cannot be undone (unless you have a backup). Proceed?"):
            return
        try:
            self.db.wipe_all_data(actor=self.user["username"], keep_admin=True)
            messagebox.showinfo(self.t("success"), "All business data wiped. Restart recommended.")
            if hasattr(self, "_refresh_students"):
                try:
                    self._refresh_students()
                except Exception:
                    pass
            if hasattr(self, "_refresh_classes"):
                try:
                    self._refresh_classes()
                except Exception:
                    pass
            if hasattr(self, "_refresh_history"):
                try:
                    self._refresh_history()
                except Exception:
                    pass
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def _apply_rtl(self) -> None:
        """Full RTL layout when UI language is Persian."""
        try:
            is_fa = self.settings.get("language") == "فارسی"
            # ttkbootstrap/tk option
            self.root.option_add("*font", ("Segoe UI", 10))
            if is_fa:
                try:
                    self.root.tk.call("tk", "scaling", 1.05)
                except Exception:
                    pass
                # Prefer right-side packing hints via tag
                self._rtl = True
            else:
                self._rtl = False
        except Exception:
            self._rtl = False

    def _set_app_icon(self) -> None:

        try:
            icon = Path(__file__).resolve().parents[2] / "assets" / "app_icon.png"
            if icon.exists():
                from PIL import Image, ImageTk
                # prefer tk PhotoImage for png
                img = tk.PhotoImage(file=str(icon))
                self.root.iconphoto(True, img)
                self._icon_ref = img  # prevent GC
        except Exception:
            pass

    def _animate_startup(self) -> None:
        """Fade-in window + soft notebook entrance."""
        try:
            self.root.attributes("-alpha", 0.0)
        except Exception:
            return

        def step(a=0.0):
            a = min(1.0, a + 0.06)
            try:
                self.root.attributes("-alpha", a)
            except Exception:
                return
            if a < 1.0:
                self.root.after(12, lambda: step(a))
            else:
                # one-shot highlight on first tab
                try:
                    self.nb.after(30, lambda: None)
                except Exception:
                    pass

        self.root.after(10, step)



    def _start_auto_sync(self) -> None:
        """Periodically write sync JSON for web import (portable, no server)."""
        if self.user.get("role") != "admin":
            return
        self._auto_sync_ms = 5 * 60 * 1000  # 5 minutes
        self._schedule_auto_sync()

    def _schedule_auto_sync(self) -> None:
        if getattr(self, "_auto_sync_ms", 0) > 0:
            self.root.after(self._auto_sync_ms, self._auto_sync_tick)

    def _auto_sync_tick(self) -> None:
        try:
            from app.utils.config import DATA_DIR
            out_dir = DATA_DIR / "sync"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / "ams_auto_sync.json"
            import json
            data = self.db.export_json_bundle()
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
        self._schedule_auto_sync()

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-r>", lambda e: self._global_refresh())
        self.root.bind("<Control-R>", lambda e: self._global_refresh())
        self.root.bind("<Control-k>", lambda e: self._global_search())
        self.root.bind("<Control-K>", lambda e: self._global_search())
        self.root.bind("<F5>", lambda e: self._global_refresh())

    def _start_auto_refresh(self) -> None:
        try:
            sec = int(self.settings.get("auto_refresh_sec") or "10")
        except Exception:
            sec = 10
        if sec < 3:
            sec = 3
        self._auto_refresh_ms = sec * 1000
        self._schedule_auto_refresh()

    def _schedule_auto_refresh(self) -> None:
        if getattr(self, "_auto_refresh_ms", 0) > 0:
            self.root.after(self._auto_refresh_ms, self._auto_refresh_tick)

    def _auto_refresh_tick(self) -> None:
        try:
            self._global_refresh(silent=True)
        except Exception:
            pass
        self._schedule_auto_refresh()

    def _global_refresh(self, silent: bool = False) -> None:
        try:
            if hasattr(self, "_render_dashboard_cards") and hasattr(self, "_dash_cards"):
                self._render_dashboard_cards()
            if hasattr(self, "_chart_canvas"):
                self._draw_status_chart()
            if hasattr(self, "_workload_tree"):
                self._refresh_workload()
            if hasattr(self, "stu_tree"):
                self._refresh_students()
            if hasattr(self, "cls_tree"):
                self._refresh_classes()
            if hasattr(self, "hist_tree"):
                self._refresh_history()
            if hasattr(self, "leave_tree"):
                self._refresh_leaves()
            if hasattr(self, "cal_canvas"):
                self._render_calendar()
            if hasattr(self, "alert_label"):
                self._update_alerts()
        except Exception:
            pass

    def _global_search(self) -> None:
        q = simpledialog.askstring("Search", "Student name or ID:")
        if not q:
            return
        rows = self.db.list_students(query=q)
        if not rows:
            messagebox.showinfo(self.t("info"), self.t("no_records"))
            return
        dlg = ttk.Toplevel(self.root)
        dlg.title(f"Search: {q}")
        dlg.geometry("520x320")
        cols = ("id", "student_id", "name", "class_name")
        tree = ttk.Treeview(dlg, columns=cols, show="headings", height=12)
        for c in cols:
            tree.heading(c, text=c, anchor=CENTER)
            tree.column(c, anchor=CENTER, width=120)
        tree.pack(fill=BOTH, expand=YES, padx=8, pady=8)
        for r in rows:
            tree.insert("", END, values=(r["id"], r["student_id"], r["name"], r.get("class_name") or ""))

    def _update_alerts(self) -> None:
        if not hasattr(self, "alert_label"):
            return
        try:
            a = self.db.today_alerts()
            txt = (
                f"Absent today: {a.get('absent_today', 0)}   |   "
                f"Late today: {a.get('late_today', 0)}   |   "
                f"Pending leaves: {a.get('pending_leaves', 0)}"
            )
            self.alert_label.configure(text=txt)
        except Exception:
            try:
                self.alert_label.configure(text="")
            except Exception:
                pass

    def _logout(self) -> None:

        self.root.destroy()

    def _on_close(self) -> None:
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()

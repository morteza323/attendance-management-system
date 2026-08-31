"""
Authentication window: First-run admin setup / Login / Register / Guest.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable, Optional

import ttkbootstrap as ttk
from ttkbootstrap.constants import *

from app.database import Database
from app.utils.config import ROLE_ADMIN, ROLE_GUEST, ROLE_PROFESSOR
from app.utils.i18n import Translator


class AuthWindow:
    def __init__(self, db: Database, translator: Translator, on_success: Callable):
        self.db = db
        self.t = translator
        self.on_success = on_success  # called with user dict or guest dict

        self.root = ttk.Window(themename="cosmo")
        self.root.title(self.t("app_title"))
        try:
            from pathlib import Path as _P
            _ic = _P(__file__).resolve().parents[2] / "assets" / "app_icon.png"
            if _ic.exists():
                _img = tk.PhotoImage(file=str(_ic))
                self.root.iconphoto(True, _img)
                self._icon_ref = _img
        except Exception:
            pass
        self.root.geometry("440x520")
        self.root.resizable(False, False)
        self._center(440, 520)

        self.container = ttk.Frame(self.root, padding=24)
        self.container.pack(fill=BOTH, expand=YES)

        if self.db.is_first_run():
            self._show_first_run()
        else:
            self._show_login()

    def _center(self, w: int, h: int) -> None:
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _clear(self) -> None:
        for w in self.container.winfo_children():
            w.destroy()

    # ── First run ──────────────────────────────────────────────────
    def _show_first_run(self) -> None:
        self._clear()
        ttk.Label(
            self.container, text=self.t("first_run_title"), font=("Segoe UI", 14, "bold")
        ).pack(pady=(0, 6))
        ttk.Label(
            self.container, text=self.t("first_run_hint"), wraplength=360, bootstyle="secondary"
        ).pack(pady=(0, 16))

        self._form_vars()
        self._add_entry(self.t("full_name"), self.fullname_var)
        self._add_entry(self.t("username"), self.user_var)
        self._add_entry(self.t("password"), self.pass_var, show="•")
        self._add_entry(self.t("confirm_password"), self.confirm_var, show="•")

        ttk.Button(
            self.container,
            text=self.t("create_admin"),
            bootstyle=SUCCESS,
            width=28,
            command=self._create_admin,
        ).pack(pady=16)

    def _create_admin(self) -> None:
        if self.pass_var.get() != self.confirm_var.get():
            messagebox.showerror(self.t("error"), self.t("password_mismatch"))
            return
        ok, msg = self.db.create_user(
            self.user_var.get(),
            self.pass_var.get(),
            self.fullname_var.get(),
            ROLE_ADMIN,
        )
        if ok:
            messagebox.showinfo(self.t("success"), self.t(msg))
            self._show_login()
        else:
            messagebox.showerror(self.t("error"), self.t(msg) if msg in ("fields_required", "username_taken") else msg)

    # ── Login ──────────────────────────────────────────────────────
    def _show_login(self) -> None:
        self._clear()
        ttk.Label(
            self.container, text=self.t("app_title"), font=("Segoe UI", 15, "bold")
        ).pack(pady=(0, 4))
        ttk.Label(self.container, text=self.t("login"), font=("Segoe UI", 11)).pack(pady=(0, 14))

        self._form_vars()
        self._add_entry(self.t("username"), self.user_var)
        self._add_entry(self.t("password"), self.pass_var, show="•")

        ttk.Button(
            self.container, text=self.t("login"), bootstyle=PRIMARY, width=28, command=self._do_login
        ).pack(pady=(12, 6))

        ttk.Separator(self.container).pack(fill=X, pady=10)

        ttk.Button(
            self.container,
            text=self.t("register"),
            bootstyle="info-outline",
            width=28,
            command=self._show_register,
        ).pack(pady=4)
        ttk.Button(
            self.container,
            text=self.t("guest"),
            bootstyle="secondary-outline",
            width=28,
            command=self._do_guest,
        ).pack(pady=4)

        self.root.bind("<Return>", lambda e: self._do_login())

    def _do_login(self) -> None:
        try:
            settings = self.db.load_settings()
            max_tries = int(settings.get("rule_lock_tries") or 5)
        except Exception:
            max_tries = 5
        user = self.db.authenticate(self.user_var.get(), self.pass_var.get(), max_attempts=max_tries)
        if user and user.get("_locked"):
            messagebox.showerror(self.t("error"), self.t("user_locked"))
            return
        if not user:
            # Student portal: name + student code
            user = self.db.authenticate_student(self.user_var.get(), self.pass_var.get())
        if user and not user.get("_locked"):
            messagebox.showinfo(self.t("success"), self.t("login_success"))
            self.root.destroy()
            self.on_success(user)
        else:
            messagebox.showerror(self.t("error"), self.t("login_failed"))

    def _do_guest(self) -> None:
        guest = {
            "id": 0,
            "username": "guest",
            "full_name": "Guest",
            "role": ROLE_GUEST,
        }
        self.root.destroy()
        self.on_success(guest)

    # ── Register ───────────────────────────────────────────────────
    def _show_register(self) -> None:
        self._clear()
        ttk.Label(
            self.container, text=self.t("register"), font=("Segoe UI", 14, "bold")
        ).pack(pady=(0, 12))

        self._form_vars()
        self._add_entry(self.t("full_name"), self.fullname_var)
        self._add_entry(self.t("username"), self.user_var)
        self._add_entry(self.t("password"), self.pass_var, show="•")
        self._add_entry(self.t("confirm_password"), self.confirm_var, show="•")

        # New users register as professor by default (admin can change later)
        ttk.Label(self.container, text=f"{self.t('role')}: {ROLE_PROFESSOR}").pack(anchor=W, pady=4)

        ttk.Button(
            self.container, text=self.t("register"), bootstyle=SUCCESS, width=28, command=self._do_register
        ).pack(pady=12)
        ttk.Button(
            self.container, text=self.t("back"), bootstyle="secondary-outline", width=28, command=self._show_login
        ).pack()

    def _do_register(self) -> None:
        if self.pass_var.get() != self.confirm_var.get():
            messagebox.showerror(self.t("error"), self.t("password_mismatch"))
            return
        ok, msg = self.db.create_user(
            self.user_var.get(),
            self.pass_var.get(),
            self.fullname_var.get(),
            ROLE_PROFESSOR,
        )
        if ok:
            messagebox.showinfo(self.t("success"), self.t(msg))
            self._show_login()
        else:
            messagebox.showerror(self.t("error"), self.t(msg) if msg in ("fields_required", "username_taken") else msg)

    # ── Helpers ────────────────────────────────────────────────────
    def _form_vars(self) -> None:
        self.user_var = tk.StringVar()
        self.pass_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        self.fullname_var = tk.StringVar()

    def _add_entry(self, label: str, var: tk.StringVar, show: str | None = None) -> None:
        ttk.Label(self.container, text=label).pack(anchor=W, pady=(6, 2))
        kwargs = {"textvariable": var, "width": 34}
        if show:
            kwargs["show"] = show
        ttk.Entry(self.container, **kwargs).pack(fill=X)

    def run(self) -> None:
        self.root.mainloop()

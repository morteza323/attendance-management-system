"""Gray placeholder text for Entry widgets (tk + ttk friendly)."""

from __future__ import annotations

import tkinter as tk
from typing import Any


def add_placeholder(entry: Any, text: str, color: str = "#94a3b8") -> None:
    """Placeholder is visual only — never stays glued to typed text."""
    placeholder = text
    state = {"showing": False}

    def _set_fg(gray: bool):
        try:
            entry.configure(foreground=color if gray else "")
        except Exception:
            try:
                entry.configure(fg=color if gray else "black")
            except Exception:
                pass

    def show():
        try:
            cur = entry.get()
        except Exception:
            return
        if cur and not state["showing"]:
            return
        try:
            entry.delete(0, tk.END)
            entry.insert(0, placeholder)
            _set_fg(True)
            state["showing"] = True
        except Exception:
            pass

    def hide(_event=None):
        if not state["showing"]:
            return
        try:
            entry.delete(0, tk.END)
            _set_fg(False)
        except Exception:
            pass
        state["showing"] = False

    def on_key_press(event):
        if not state["showing"]:
            return
        if event.keysym in ("BackSpace", "Delete", "Tab", "Return", "Escape",
                            "Left", "Right", "Up", "Down", "Home", "End",
                            "Shift_L", "Shift_R", "Control_L", "Control_R"):
            if event.keysym in ("BackSpace", "Delete"):
                hide()
            return
        # printable → clear placeholder so only new text remains
        if len(getattr(event, "char", "") or "") == 1:
            hide()

    def on_focus_out(_event=None):
        try:
            cur = entry.get().strip()
        except Exception:
            return
        if not cur or cur == placeholder:
            show()

    def get_value() -> str:
        if state["showing"]:
            return ""
        try:
            cur = entry.get().strip()
        except Exception:
            return ""
        if cur == placeholder or cur.startswith("Type "):
            return ""
        return cur

    entry._placeholder_get = get_value  # type: ignore
    entry.bind("<FocusIn>", hide, add="+")
    entry.bind("<FocusOut>", on_focus_out, add="+")
    entry.bind("<KeyPress>", on_key_press, add="+")
    entry.after(80, show)


def entry_value(entry) -> str:
    getter = getattr(entry, "_placeholder_get", None)
    if callable(getter):
        return getter()
    try:
        v = entry.get().strip()
        return "" if v.startswith("Type ") else v
    except Exception:
        return ""

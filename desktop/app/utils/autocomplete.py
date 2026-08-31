"""Reusable Listbox autocomplete with mouse + arrow-key navigation."""

from __future__ import annotations

import tkinter as tk
from typing import Callable, List, Optional


def bind_autocomplete(
    entry: tk.Widget,
    listbox: tk.Listbox,
    suggest_fn: Callable[[str], List[str]],
    on_accept: Optional[Callable[[str], None]] = None,
    max_height: int = 6,
) -> None:
    """Typing filters; Up/Down move selection without resetting; Enter accepts."""

    state = {"items": [], "nav": False}
    NAV_KEYS = {
        "Up", "Down", "Return", "Tab", "Escape",
        "Prior", "Next", "Home", "End",
        "Left", "Right", "Shift_L", "Shift_R",
        "Control_L", "Control_R", "Alt_L", "Alt_R",
    }

    def hide():
        try:
            listbox.pack_forget()
        except Exception:
            pass

    def show_items(items: List[str]):
        listbox.delete(0, tk.END)
        state["items"] = items
        if not items:
            hide()
            return
        for it in items[:50]:
            listbox.insert(tk.END, it)
        listbox.configure(height=min(max_height, max(1, len(items[:50]))))
        try:
            listbox.pack(fill=tk.X)
        except Exception:
            pass
        listbox.selection_clear(0, tk.END)
        listbox.selection_set(0)
        listbox.activate(0)

    def current_query() -> str:
        try:
            return entry.get().strip()
        except Exception:
            return ""

    def accept(idx: Optional[int] = None):
        if idx is None:
            sel = listbox.curselection()
            idx = sel[0] if sel else 0
        items = state["items"]
        if not items:
            hide()
            return
        idx = max(0, min(idx, len(items) - 1))
        value = items[idx]
        try:
            entry.delete(0, tk.END)
            entry.insert(0, value)
        except Exception:
            pass
        hide()
        if on_accept:
            on_accept(value)

    def on_key(event=None):
        if event is not None:
            key = getattr(event, "keysym", "")
            if key in NAV_KEYS or state.get("nav"):
                return
        q = current_query()
        # ignore placeholder-looking long hints
        if not q:
            hide()
            return
        try:
            items = suggest_fn(q) or []
        except Exception:
            items = []
        show_items(items)

    def on_down(event):
        state["nav"] = True
        try:
            if not listbox.winfo_ismapped():
                # open without treating as nav-reset
                state["nav"] = False
                q = current_query()
                if q:
                    try:
                        items = suggest_fn(q) or []
                    except Exception:
                        items = []
                    show_items(items)
                return "break"
            sel = listbox.curselection()
            i = (sel[0] + 1) if sel else 0
            if i >= listbox.size():
                i = 0
            listbox.selection_clear(0, tk.END)
            listbox.selection_set(i)
            listbox.activate(i)
            listbox.see(i)
        finally:
            state["nav"] = False
        return "break"

    def on_up(event):
        state["nav"] = True
        try:
            if not listbox.winfo_ismapped():
                return "break"
            sel = listbox.curselection()
            i = (sel[0] - 1) if sel else listbox.size() - 1
            if i < 0:
                i = listbox.size() - 1
            listbox.selection_clear(0, tk.END)
            listbox.selection_set(i)
            listbox.activate(i)
            listbox.see(i)
        finally:
            state["nav"] = False
        return "break"

    def on_return(event):
        if listbox.winfo_ismapped() and state["items"]:
            accept()
            return "break"
        return None

    def on_escape(_event):
        hide()
        return "break"

    def on_click(_event):
        sel = listbox.curselection()
        if sel:
            accept(sel[0])

    entry.bind("<KeyRelease>", on_key, add="+")
    entry.bind("<Down>", on_down, add="+")
    entry.bind("<Up>", on_up, add="+")
    entry.bind("<Return>", on_return, add="+")
    entry.bind("<Tab>", on_return, add="+")
    entry.bind("<Escape>", on_escape, add="+")
    listbox.bind("<ButtonRelease-1>", on_click)
    listbox.bind("<Return>", lambda e: accept())
    listbox.bind("<Double-Button-1>", lambda e: accept())

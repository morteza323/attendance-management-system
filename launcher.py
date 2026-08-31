#!/usr/bin/env python3
"""
Graphical launcher for Attendance Management System v16.
Double-click this file (or run: python launcher.py)
"""

from __future__ import annotations

import os
import subprocess
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DESKTOP = ROOT / "desktop"
WEB = ROOT / "web" / "index.html"
REQ = ROOT / "requirements.txt"


def _run(cmd: list[str], cwd: Path | None = None) -> int:
    try:
        return subprocess.call(cmd, cwd=str(cwd or ROOT))
    except Exception as exc:
        print(exc)
        return 1


def launch_desktop() -> None:
    env = os.environ.copy()
    _run([sys.executable, "main.py"], cwd=DESKTOP)


def launch_web() -> None:
    webbrowser.open(WEB.resolve().as_uri())


def install_deps() -> None:
    _run([sys.executable, "-m", "pip", "install", "-r", str(REQ)])


def main() -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError:
        print("tkinter not available. Use: cd desktop && python main.py")
        sys.exit(1)

    try:
        import ttkbootstrap as ttk
        use_boot = True
    except ImportError:
        import tkinter.ttk as ttk
        use_boot = False

    if use_boot:
        root = ttk.Window(themename="cosmo")
    else:
        root = tk.Tk()

    root.title("Attendance Management System — Launcher")
    try:
        icon = ROOT / "assets" / "app_icon.png"
        if icon.exists():
            img = tk.PhotoImage(file=str(icon))
            root.iconphoto(True, img)
            root._icon = img
    except Exception:
        pass
    root.geometry("420x360")
    root.resizable(False, False)

    # center
    root.update_idletasks()
    w, h = 420, 360
    x = (root.winfo_screenwidth() // 2) - (w // 2)
    y = (root.winfo_screenheight() // 2) - (h // 2)
    root.geometry(f"{w}x{h}+{x}+{y}")

    frame = ttk.Frame(root, padding=28)
    frame.pack(fill="both", expand=True)

    title = ttk.Label(frame, text="Attendance Management System", font=("Segoe UI", 14, "bold"))
    title.pack(pady=(0, 4))
    ttk.Label(frame, text="v16  ·  Choose what to open").pack(pady=(0, 20))

    def btn(text, command, style=None):
        kwargs = {"text": text, "command": command, "width": 28}
        if use_boot and style:
            kwargs["bootstyle"] = style
        b = ttk.Button(frame, **kwargs)
        b.pack(pady=6)
        return b

    btn("Desktop Application", launch_desktop, "success")
    btn("Web Version (browser)", launch_web, "info")
    btn("Install / Update packages", install_deps, "secondary")
    btn("Exit", root.destroy, "secondary-outline" if use_boot else None)

    root.mainloop()


if __name__ == "__main__":
    main()

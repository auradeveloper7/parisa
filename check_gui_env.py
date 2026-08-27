#!/usr/bin/env python3
"""Diagnose why Tkinter GUI may show a blank/white window on macOS."""

from __future__ import annotations

import subprocess
import sys
import tkinter as tk


def macos_dark_mode() -> bool | None:
    if sys.platform != "darwin":
        return None
    try:
        r = subprocess.run(
            ["defaults", "read", "-g", "AppleInterfaceStyle"],
            capture_output=True,
            text=True,
            check=False,
        )
        return r.returncode == 0 and "Dark" in r.stdout
    except OSError:
        return None


def main() -> None:
    root = tk.Tk()
    root.withdraw()

    tk_ver = float(tk.TkVersion)
    patch = root.tk.call("info", "patchlevel")
    tcl_lib = root.tk.eval("set tcl_library")
    tk_lib = root.tk.eval("set tk_library")
    dark = macos_dark_mode()
    root.destroy()

    print("=== GUI Environment Check ===")
    print(f"Python:     {sys.version.split()[0]}")
    print(f"Executable: {sys.executable}")
    print(f"Platform:   {sys.platform}")
    print(f"Tk version: {tk_ver} ({patch})")
    print(f"tcl_library: {tcl_lib}")
    print(f"tk_library:  {tk_lib}")
    if dark is not None:
        print(f"macOS Dark Mode: {'ON' if dark else 'OFF'}")

    problems: list[str] = []
    if sys.platform == "darwin" and tk_ver < 8.6:
        problems.append(
            "Tk 8.5 from Apple (system Python). On macOS Sequoia + Retina this often "
            "shows a blank/white window even though widgets exist."
        )
    if sys.platform == "darwin" and tk_ver < 8.6 and dark:
        problems.append(
            "Dark Mode + Tk 8.5 is a known bad combination (labels/entries may not paint)."
        )
    if "/CommandLineTools/" in sys.executable or "/usr/bin/python" in sys.executable:
        problems.append(
            "You are using Apple Command Line Tools Python, not python.org or Homebrew."
        )

    print()
    if problems:
        print("PROBLEMS:")
        for i, p in enumerate(problems, 1):
            print(f"  {i}. {p}")
        print()
        print("FIX (recommended):")
        print("  1. Install Python 3.12+ from https://www.python.org/downloads/")
        print("     OR: brew install python@3.12")
        print("  2. Run dashboard with that Python, e.g.:")
        print("     python3.12 dashboard.py")
        print("  3. Verify Tk >= 8.6:")
        print("     python3.12 -c \"import tkinter as tk; print(tk.TkVersion)\"")
        print()
        print("Why it works on another PC:")
        print("  That machine likely has Python linked to Tk 8.6+, not Apple Tk 8.5.")
        sys.exit(1)

    print("OK: Tk version looks fine for macOS GUI.")
    sys.exit(0)


if __name__ == "__main__":
    main()

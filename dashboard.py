#!/usr/bin/env python3
"""
Trading Bot Panel — same Tk layout as tk_test.py (proven visible on this Mac).

UI only. No broker, browser, main.py, or orders.
"""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox

# Exact palette from tk_test.py (user confirmed it renders)
BG = "#cfe8ff"
YELLOW = "#ffcc00"
BLACK = "#000000"
WHITE = "#ffffff"
GREEN = "#4caf50"
BLUE = "#2563eb"


@dataclass
class FormData:
    username: str = ""
    password: str = ""
    broker: str = ""
    quantity: str = ""
    price: str = ""
    start_h: str = "09"
    start_m: str = "30"
    start_s: str = "15"
    start_ms: str = "250"
    end_h: str = "14"
    end_m: str = "30"
    end_s: str = "00"
    end_ms: str = "500"


saved = FormData()
_test_mode = False


def on_save() -> None:
    global saved
    saved = FormData(
        username=var_username.get(),
        password=var_password.get(),
        broker=var_broker.get(),
        quantity=var_quantity.get(),
        price=var_price.get(),
        start_h=var_sh.get(),
        start_m=var_sm.get(),
        start_s=var_ss.get(),
        start_ms=var_sms.get(),
        end_h=var_eh.get(),
        end_m=var_em.get(),
        end_s=var_es.get(),
        end_ms=var_ems.get(),
    )
    if not _test_mode:
        messagebox.showinfo("ذخیره", "تنظیمات در حافظه برنامه ذخیره شد.")


def add_label(parent: tk.Frame, text: str) -> None:
    tk.Label(parent, text=text, bg=YELLOW, fg=BLACK, font=("Arial", 12, "bold"), anchor="w", padx=6, pady=3).pack(
        fill="x", pady=(8, 2))


def add_entry(parent: tk.Frame, var: tk.StringVar, show: str | None = None, width: int = 40) -> tk.Entry:
    kw = dict(textvariable=var, width=width, bg=WHITE, fg=BLACK, font=("Arial", 12), relief="sunken", bd=2)
    if show:
        kw["show"] = show
    e = tk.Entry(parent, **kw)
    e.pack(fill="x", pady=(0, 4))
    return e


def add_time_row(parent: tk.Frame, title: str, vars_: tuple[tk.StringVar, ...]) -> None:
    add_label(parent, title)
    row = tk.Frame(parent, bg=BG)
    row.pack(fill="x", pady=(0, 4))
    for name, var, w in zip(("Hour", "Min", "Sec", "Ms"), vars_, (4, 4, 4, 5)):
        cell = tk.Frame(row, bg=BG)
        cell.pack(side="left", padx=(0, 10))
        tk.Label(cell, text=name, bg=BG, fg=BLACK, font=("Arial", 10)).pack(anchor="w")
        tk.Entry(cell, textvariable=var, width=w, bg=WHITE, fg=BLACK, font=("Arial", 12), relief="sunken", bd=2).pack()


# --- Build UI (same pattern as tk_test.py) ---
root = tk.Tk()
root.title("Trading Bot Panel")
root.geometry("900x700")
root.minsize(860, 680)
root.configure(bg=BG)

frame = tk.Frame(root, bg=BG, padx=16, pady=8)
frame.pack(expand=True, fill="both")

tk.Label(frame, text="TRADING BOT PANEL", bg=YELLOW, fg=BLACK, font=("Arial", 22, "bold"), pady=8).pack(
    fill="x", pady=(0, 8))

var_username = tk.StringVar()
var_password = tk.StringVar()
var_broker = tk.StringVar()
var_quantity = tk.StringVar(value="1")
var_price = tk.StringVar()

add_label(frame, "Username")
entry_username = add_entry(frame, var_username)
add_label(frame, "Password")
entry_password = add_entry(frame, var_password, show="*")
add_label(frame, "Kargori / Broker")
entry_broker = add_entry(frame, var_broker)
add_label(frame, "Quantity / Tedad")
entry_quantity = add_entry(frame, var_quantity, width=12)
add_label(frame, "Price / Gheymat")
entry_price = add_entry(frame, var_price, width=12)

var_sh = tk.StringVar(value="09")
var_sm = tk.StringVar(value="30")
var_ss = tk.StringVar(value="15")
var_sms = tk.StringVar(value="250")
add_time_row(frame, "Start Time (09:30:15.250)", (var_sh, var_sm, var_ss, var_sms))

var_eh = tk.StringVar(value="14")
var_em = tk.StringVar(value="30")
var_es = tk.StringVar(value="00")
var_ems = tk.StringVar(value="500")
add_time_row(frame, "End Time (14:30:00.500)", (var_eh, var_em, var_es, var_ems))

tk.Button(
    frame, text="Save Settings / Zakhire", command=on_save,
    bg=BLUE, fg=WHITE, font=("Arial", 13, "bold"), relief="raised", bd=2, padx=16, pady=8,
).pack(pady=(12, 4))

root.update_idletasks()
print("UI_CREATED", flush=True)


def run_self_test() -> None:
    global _test_mode
    _test_mode = True

    def _check() -> None:
        root.update_idletasks()
        assert entry_username.winfo_width() > 20, entry_username.winfo_width()
        assert entry_username.winfo_ismapped() == 1
        var_username.set("TEST_USER")
        on_save()
        assert saved.username == "TEST_USER"
        print("SELF_TEST_PASSED", flush=True)
        root.destroy()

    root.after(200, _check)
    root.mainloop()


if __name__ == "__main__":
    import sys
    if "--test" in sys.argv:
        run_self_test()
    else:
        root.mainloop()

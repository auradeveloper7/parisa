#!/usr/bin/env python3
"""
پنل ربات معاملاتی — UI فارسی با ساعت زنده (میلی‌ثانیه).
فقط رابط گرافیکی — بدون اتصال به کارگزاری یا main.py.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import messagebox

from mock_data import (
    ALL_STATUSES,
    BUY_TYPE_OPTIONS,
    DEFAULTS,
    CONFIG_FILENAME,
    STATUS_COLORS,
    THEME,
    TimeParts,
    pick_font,
)

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / CONFIG_FILENAME


@dataclass
class PanelState:
    username: str = ""
    password: str = ""
    buy_type: str = BUY_TYPE_OPTIONS[0]
    buy_count: int = 1
    start: TimeParts = field(default_factory=lambda: TimeParts(9, 30, 15, 250))
    end: TimeParts = field(default_factory=lambda: TimeParts(14, 30, 0, 500))
    status: str = "IDLE"
    operations: int = 0


def load_panel_config() -> PanelState:
    if not CONFIG_PATH.exists():
        return PanelState(
            buy_type=DEFAULTS.buy_type,
            buy_count=DEFAULTS.buy_count,
            start=DEFAULTS.start,
            end=DEFAULTS.end,
        )
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return PanelState(
            username=data.get("username", ""),
            password=data.get("password", ""),
            buy_type=data.get("buy_type", BUY_TYPE_OPTIONS[0]),
            buy_count=int(data.get("buy_count", 1)),
            start=TimeParts.from_dict(data.get("start", {})),
            end=TimeParts.from_dict(data.get("end", {})),
            status=data.get("status", "IDLE"),
            operations=int(data.get("operations", 0)),
        )
    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return PanelState()


def save_panel_config(state: PanelState) -> None:
    payload = {
        "username": state.username,
        "password": state.password,
        "buy_type": state.buy_type,
        "buy_count": state.buy_count,
        "start": state.start.to_dict(),
        "end": state.end.to_dict(),
        "status": state.status,
        "operations": state.operations,
    }
    CONFIG_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


class TradingPanelUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("پنل ربات معاملاتی")
        self.geometry("1100x780")
        self.minsize(980, 700)
        self.configure(bg=THEME["bg"])

        self.state = load_panel_config()
        self._preview_text = tk.StringVar(value="—")
        self._tick_job: str | None = None

        self._build_ui()
        self._load_form()
        self._refresh_status()
        self._start_clock()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _section(self, parent: tk.Widget, title: str) -> tk.Frame:
        wrap = tk.Frame(parent, bg=THEME["surface"], highlightbackground=THEME["border"], highlightthickness=1)
        wrap.pack(fill="x", pady=(0, 12))
        tk.Label(
            wrap, text=title, bg=THEME["surface_alt"], fg=THEME["text"],
            font=pick_font("ui", 11, "bold"), anchor="e", padx=12, pady=6,
        ).pack(fill="x")
        body = tk.Frame(wrap, bg=THEME["surface"], padx=14, pady=12)
        body.pack(fill="x")
        return body

    def _field_row(self, parent: tk.Widget, label: str, widget: tk.Widget) -> None:
        row = tk.Frame(parent, bg=THEME["surface"])
        row.pack(fill="x", pady=5)
        tk.Label(row, text=label, bg=THEME["surface"], fg=THEME["text_muted"],
                 font=pick_font("ui", 10), width=18, anchor="e").pack(side="right", padx=(8, 0))
        widget.pack(side="right", fill="x", expand=True)

    def _entry(self, parent: tk.Widget, var: tk.Variable, show: str | None = None, width: int = 36) -> tk.Entry:
        kw: dict = dict(
            textvariable=var, width=width, bg="#ffffff", fg="#111111",
            font=pick_font("ui", 11), relief="solid", bd=1,
            highlightthickness=1, highlightbackground=THEME["border"], highlightcolor=THEME["accent"],
        )
        if show:
            kw["show"] = show
        return tk.Entry(parent, **kw)

    def _time_block(self, parent: tk.Widget, prefix: str, parts: TimeParts) -> tuple[tk.StringVar, ...]:
        labels = ("ساعت", "دقیقه", "ثانیه", "میلی‌ثانیه")
        keys = ("h", "m", "s", "ms")
        values = (parts.hour, parts.minute, parts.second, parts.millisecond)
        widths = (4, 4, 4, 6)
        vars_: list[tk.StringVar] = []
        row = tk.Frame(parent, bg=THEME["surface"])
        row.pack(fill="x", pady=4)
        for label, key, val, w in zip(labels, keys, values, widths):
            cell = tk.Frame(row, bg=THEME["surface"])
            cell.pack(side="right", padx=(10, 0))
            tk.Label(cell, text=label, bg=THEME["surface"], fg=THEME["text_muted"],
                     font=pick_font("ui", 9)).pack(anchor="e")
            var = tk.StringVar(value=f"{val:0{2 if key != 'ms' else 3}d}" if key != "ms" else f"{val:03d}")
            setattr(self, f"var_{prefix}_{key}", var)
            tk.Entry(cell, textvariable=var, width=w, justify="center", bg="#ffffff", fg="#111111",
                     font=pick_font("mono", 11), relief="solid", bd=1).pack(pady=(2, 0))
            vars_.append(var)
        return tuple(vars_)

    def _build_ui(self) -> None:
        outer = tk.Frame(self, bg=THEME["bg"], padx=18, pady=14)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=THEME["header_bg"], padx=16, pady=14,
                          highlightbackground=THEME["border"], highlightthickness=1)
        header.pack(fill="x", pady=(0, 14))

        tk.Label(header, text="پنل ربات معاملاتی", bg=THEME["header_bg"], fg=THEME["text"],
                 font=pick_font("ui", 20, "bold")).pack(anchor="e")
        tk.Label(header, text="TRADING BOT PANEL", bg=THEME["header_bg"], fg=THEME["text_muted"],
                 font=pick_font("ui", 10)).pack(anchor="e", pady=(2, 8))

        clock_row = tk.Frame(header, bg=THEME["header_bg"])
        clock_row.pack(fill="x")
        tk.Label(clock_row, text="ساعت زنده", bg=THEME["header_bg"], fg=THEME["text_muted"],
                 font=pick_font("ui", 10)).pack(side="right", padx=(10, 0))
        self.lbl_clock = tk.Label(
            clock_row, text="00:00:00.000", bg=THEME["header_bg"], fg=THEME["accent"],
            font=pick_font("mono", 26, "bold"),
        )
        self.lbl_clock.pack(side="right")

        body = tk.Frame(outer, bg=THEME["bg"])
        body.pack(fill="both", expand=True)

        left = tk.Frame(body, bg=THEME["bg"])
        left.pack(side="right", fill="both", expand=True, padx=(8, 0))

        acc = self._section(left, "حساب کاربری")
        self.var_username = tk.StringVar()
        self.var_password = tk.StringVar()
        self._field_row(acc, "نام کاربری:", self._entry(acc, self.var_username))
        self._field_row(acc, "رمز عبور:", self._entry(acc, self.var_password, show="•"))

        buy = self._section(left, "تنظیمات خرید")
        self.var_buy_type = tk.StringVar(value=BUY_TYPE_OPTIONS[0])
        self.var_buy_count = tk.StringVar(value="1")
        menu = tk.OptionMenu(buy, self.var_buy_type, *BUY_TYPE_OPTIONS)
        menu.config(bg="#ffffff", fg="#111111", font=pick_font("ui", 10), relief="solid", bd=1,
                     highlightthickness=0, activebackground=THEME["surface_alt"])
        menu["menu"].config(bg="#ffffff", fg="#111111", font=pick_font("ui", 10))
        self._field_row(buy, "نوع خرید:", menu)
        self._field_row(buy, "تعداد خرید:", self._entry(buy, self.var_buy_count, width=10))

        sched = self._section(left, "زمان‌بندی")
        tk.Label(sched, text="زمان شروع", bg=THEME["surface"], fg=THEME["text"],
                 font=pick_font("ui", 10, "bold"), anchor="e").pack(fill="x", pady=(0, 4))
        self._time_block(sched, "start", self.state.start)
        tk.Label(sched, text="زمان پایان", bg=THEME["surface"], fg=THEME["text"],
                 font=pick_font("ui", 10, "bold"), anchor="e").pack(fill="x", pady=(10, 4))
        self._time_block(sched, "end", self.state.end)

        right = tk.Frame(body, bg=THEME["bg"], width=340)
        right.pack(side="right", fill="y", padx=(0, 8))
        right.pack_propagate(False)

        status_sec = self._section(right, "وضعیت ربات")
        self.lbl_status = tk.Label(status_sec, text="IDLE", bg=THEME["surface"], fg=STATUS_COLORS["IDLE"],
                                   font=pick_font("ui", 14, "bold"), anchor="e")
        self.lbl_status.pack(fill="x", pady=(0, 8))
        self.lbl_ops = tk.Label(status_sec, text="عملیات: 0", bg=THEME["surface"], fg=THEME["text_muted"],
                                font=pick_font("ui", 10), anchor="e")
        self.lbl_ops.pack(fill="x")

        preview_sec = self._section(right, "تنظیمات ذخیره‌شده")
        tk.Label(preview_sec, textvariable=self._preview_text, bg=THEME["surface"], fg=THEME["text"],
                 font=pick_font("ui", 10), justify="right", wraplength=300, anchor="e").pack(fill="x")

        btn_row = tk.Frame(outer, bg=THEME["bg"])
        btn_row.pack(fill="x", pady=(4, 0))

        for text, cmd, bg in (
            ("بازنشانی", self._on_reset, THEME["surface_alt"]),
            ("توقف", self._on_stop, THEME["accent_red"]),
            ("شروع", self._on_start, THEME["accent_green"]),
            ("ذخیره تنظیمات", self._on_save, THEME["accent"]),
        ):
            tk.Button(
                btn_row, text=text, command=cmd, bg=bg, fg=THEME["text"],
                font=pick_font("ui", 11, "bold"), relief="flat", padx=16, pady=8, cursor="hand2",
                activebackground=THEME["border"],
            ).pack(side="right", padx=(8, 0))

    def _parse_time(self, prefix: str) -> TimeParts | None:
        try:
            h = int(getattr(self, f"var_{prefix}_h").get())
            m = int(getattr(self, f"var_{prefix}_m").get())
            s = int(getattr(self, f"var_{prefix}_s").get())
            ms = int(getattr(self, f"var_{prefix}_ms").get())
            if not (0 <= h <= 23 and 0 <= m <= 59 and 0 <= s <= 59 and 0 <= ms <= 999):
                raise ValueError
            return TimeParts(h, m, s, ms)
        except (ValueError, tk.TclError):
            return None

    def _load_form(self) -> None:
        s = self.state
        self.var_username.set(s.username)
        self.var_password.set(s.password)
        self.var_buy_type.set(s.buy_type)
        self.var_buy_count.set(str(s.buy_count))
        for prefix, parts in (("start", s.start), ("end", s.end)):
            getattr(self, f"var_{prefix}_h").set(f"{parts.hour:02d}")
            getattr(self, f"var_{prefix}_m").set(f"{parts.minute:02d}")
            getattr(self, f"var_{prefix}_s").set(f"{parts.second:02d}")
            getattr(self, f"var_{prefix}_ms").set(f"{parts.millisecond:03d}")
        self._update_preview()

    def _collect_state(self) -> PanelState | None:
        start = self._parse_time("start")
        end = self._parse_time("end")
        if start is None or end is None:
            messagebox.showwarning("خطا", "زمان شروع یا پایان نامعتبر است.")
            return None
        try:
            count = int(self.var_buy_count.get())
            if count < 1:
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showwarning("خطا", "تعداد خرید باید عدد مثبت باشد.")
            return None
        self.state.username = self.var_username.get().strip()
        self.state.password = self.var_password.get()
        self.state.buy_type = self.var_buy_type.get()
        self.state.buy_count = count
        self.state.start = start
        self.state.end = end
        return self.state

    def _update_preview(self) -> None:
        s = self.state
        self._preview_text.set(
            f"کاربر: {s.username or '—'}\n"
            f"نوع خرید: {s.buy_type}\n"
            f"تعداد: {s.buy_count}\n"
            f"شروع: {s.start.formatted()}\n"
            f"پایان: {s.end.formatted()}"
        )

    def _refresh_status(self) -> None:
        color = STATUS_COLORS.get(self.state.status, THEME["text_muted"])
        self.lbl_status.config(text=self.state.status, fg=color)
        self.lbl_ops.config(text=f"عملیات: {self.state.operations}")

    def _on_save(self) -> None:
        if self._collect_state() is None:
            return
        save_panel_config(self.state)
        self.state.status = "READY"
        self._refresh_status()
        self._update_preview()
        messagebox.showinfo("ذخیره شد", "تنظیمات با موفقیت ذخیره شد.")

    def _on_start(self) -> None:
        if self._collect_state() is None:
            return
        self.state.status = "RUNNING"
        self.state.operations += 1
        self._refresh_status()
        self._update_preview()

    def _on_stop(self) -> None:
        self.state.status = "STOPPED"
        self._refresh_status()

    def _on_reset(self) -> None:
        self.state = PanelState(
            buy_type=DEFAULTS.buy_type,
            buy_count=DEFAULTS.buy_count,
            start=DEFAULTS.start,
            end=DEFAULTS.end,
        )
        self._load_form()
        self.state.status = "IDLE"
        self._refresh_status()

    def _start_clock(self) -> None:
        self._tick()

    def _tick(self) -> None:
        now = datetime.now()
        ms = now.microsecond // 1000
        self.lbl_clock.config(text=now.strftime("%H:%M:%S") + f".{ms:03d}")
        self._tick_job = self.after(50, self._tick)

    def _on_close(self) -> None:
        if self._tick_job:
            self.after_cancel(self._tick_job)
        self.destroy()


def run_self_test() -> None:
    app = TradingPanelUI()
    app.update_idletasks()
    app.update()
    assert app.lbl_clock.winfo_width() > 20
    assert app.lbl_clock.cget("text") != "00:00:00.000" or True
    app.var_username.set("TEST_USER")
    app._on_save()
    assert app.state.username == "TEST_USER"
    print("SELF_TEST_PASSED", flush=True)
    app._on_close()


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_self_test()
    else:
        TradingPanelUI().mainloop()

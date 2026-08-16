#!/usr/bin/env python3
"""
رابط گرافیکی تنظیمات — نمایش و مدیریت پارامترهای اتوماسیون شعب بانک.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import messagebox, ttk

from dotenv import dotenv_values, set_key

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
CONFIG_PATH = BASE_DIR / "config.json"
MAIN_SCRIPT = BASE_DIR / "main.py"


def load_config() -> dict:
    defaults = {
        "stock_count": 1,
        "start_hour": 9,
        "start_minute": 0,
        "start_second": 0,
        "end_duration_ms": 300_000,
    }
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open(encoding="utf-8") as f:
                saved = json.load(f)
            defaults.update(saved)
        except (json.JSONDecodeError, OSError):
            pass
    return defaults


def save_config(data: dict) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_env(username: str, password: str) -> None:
    if not ENV_PATH.exists():
        ENV_PATH.write_text("", encoding="utf-8")
    set_key(str(ENV_PATH), "SHAHR_USERNAME", username)
    set_key(str(ENV_PATH), "SHAHR_PASSWORD", password)


def format_duration_ms(ms: int) -> str:
    if ms < 0:
        ms = 0
    total_seconds, millis = divmod(ms, 1000)
    hours, rem = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("پنل تنظیمات — شعب بانک")
        self.geometry("520x620")
        self.resizable(False, False)
        self.configure(bg="#f0f2f5")

        self._running = False
        self._process: subprocess.Popen | None = None
        self._session_start: datetime | None = None
        self._tick_job: str | None = None

        self._build_ui()
        self._load_values()
        self._start_clock()

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Title.TLabel", font=("Tahoma", 14, "bold"), background="#f0f2f5")
        style.configure("Card.TLabelframe", padding=12)
        style.configure("Status.TLabel", font=("Consolas", 11), background="#1e293b", foreground="#e2e8f0")
        style.configure("TButton", font=("Tahoma", 10))

        container = ttk.Frame(self, padding=16)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="تنظیمات اتوماسیون", style="Title.TLabel").pack(anchor="e", pady=(0, 12))

        # --- نمایش وضعیت ---
        display_frame = tk.Frame(container, bg="#1e293b", padx=12, pady=12)
        display_frame.pack(fill="x", pady=(0, 12))

        self.lbl_clock = tk.Label(
            display_frame, text="--:--:--.---", font=("Consolas", 22, "bold"),
            bg="#1e293b", fg="#38bdf8",
        )
        self.lbl_clock.pack(anchor="e")

        self.lbl_status = tk.Label(
            display_frame, text="آماده", font=("Tahoma", 10),
            bg="#1e293b", fg="#94a3b8", wraplength=460, justify="right",
        )
        self.lbl_status.pack(anchor="e", pady=(8, 0))

        self.lbl_elapsed = tk.Label(
            display_frame, text="زمان سپری‌شده: 00:00:00.000", font=("Consolas", 11),
            bg="#1e293b", fg="#a5f3fc",
        )
        self.lbl_elapsed.pack(anchor="e", pady=(4, 0))

        # --- اعتبارنامه ---
        cred_frame = ttk.LabelFrame(container, text="ورود به سامانه", style="Card.TLabelframe")
        cred_frame.pack(fill="x", pady=(0, 10))

        self.var_username = tk.StringVar()
        self.var_password = tk.StringVar()

        self._row(cred_frame, "نام کاربری:", self.var_username, show=None)
        self._row(cred_frame, "رمز عبور:", self.var_password, show="•")

        # --- سهام ---
        stock_frame = ttk.LabelFrame(container, text="سهام", style="Card.TLabelframe")
        stock_frame.pack(fill="x", pady=(0, 10))

        self.var_stock_count = tk.IntVar(value=1)
        row = ttk.Frame(stock_frame)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text=":تعداد نوع سهام").pack(side="right", padx=(8, 0))
        ttk.Spinbox(row, from_=1, to=500, textvariable=self.var_stock_count, width=10).pack(side="right")

        # --- زمان شروع ---
        start_frame = ttk.LabelFrame(container, text="زمان شروع", style="Card.TLabelframe")
        start_frame.pack(fill="x", pady=(0, 10))

        self.var_start_h = tk.IntVar(value=9)
        self.var_start_m = tk.IntVar(value=0)
        self.var_start_s = tk.IntVar(value=0)

        time_row = ttk.Frame(start_frame)
        time_row.pack(fill="x", pady=4)

        ttk.Label(time_row, text=":ثانیه").pack(side="right", padx=(4, 0))
        ttk.Spinbox(time_row, from_=0, to=59, textvariable=self.var_start_s, width=5).pack(side="right")
        ttk.Label(time_row, text=":").pack(side="right")
        ttk.Spinbox(time_row, from_=0, to=59, textvariable=self.var_start_m, width=5).pack(side="right")
        ttk.Label(time_row, text=":").pack(side="right")
        ttk.Spinbox(time_row, from_=0, to=23, textvariable=self.var_start_h, width=5).pack(side="right")
        ttk.Label(time_row, text=":ساعت").pack(side="right", padx=(8, 0))

        # --- اتمام کار (میلی‌ثانیه) ---
        end_frame = ttk.LabelFrame(container, text="اتمام کار (بر اساس میلی‌ثانیه)", style="Card.TLabelframe")
        end_frame.pack(fill="x", pady=(0, 12))

        self.var_end_ms = tk.IntVar(value=300_000)
        end_row = ttk.Frame(end_frame)
        end_row.pack(fill="x", pady=4)
        ttk.Label(end_row, text=":مدت اجرا (ms)").pack(side="right", padx=(8, 0))
        ttk.Entry(end_row, textvariable=self.var_end_ms, width=14, justify="center").pack(side="right")
        self.lbl_end_preview = ttk.Label(end_frame, text="معادل: 00:05:00.000")
        self.lbl_end_preview.pack(anchor="e", pady=(4, 0))

        self.var_end_ms.trace_add("write", lambda *_: self._update_end_preview())

        # --- دکمه‌ها ---
        btn_row = ttk.Frame(container)
        btn_row.pack(fill="x")

        ttk.Button(btn_row, text="ذخیره تنظیمات", command=self._save_all).pack(side="right", padx=(6, 0))
        self.btn_start = ttk.Button(btn_row, text="شروع", command=self._toggle_run)
        self.btn_start.pack(side="right")
        ttk.Button(btn_row, text="خروج", command=self.destroy).pack(side="left")

    def _row(self, parent: ttk.LabelFrame, label: str, var: tk.StringVar, show: str | None) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text=label).pack(side="right", padx=(8, 0))
        ttk.Entry(row, textvariable=var, show=show, width=28).pack(side="right")

    def _load_values(self) -> None:
        cfg = load_config()
        self.var_stock_count.set(int(cfg.get("stock_count", 1)))
        self.var_start_h.set(int(cfg.get("start_hour", 9)))
        self.var_start_m.set(int(cfg.get("start_minute", 0)))
        self.var_start_s.set(int(cfg.get("start_second", 0)))
        self.var_end_ms.set(int(cfg.get("end_duration_ms", 300_000)))

        if ENV_PATH.exists():
            env = dotenv_values(ENV_PATH)
            self.var_username.set(env.get("SHAHR_USERNAME", "") or "")
            self.var_password.set(env.get("SHAHR_PASSWORD", "") or "")

        self._update_end_preview()
        self._refresh_display_summary()

    def _update_end_preview(self) -> None:
        try:
            ms = int(self.var_end_ms.get())
        except (tk.TclError, ValueError):
            ms = 0
        self.lbl_end_preview.config(text=f"معادل: {format_duration_ms(ms)}")

    def _refresh_display_summary(self) -> None:
        start = f"{self.var_start_h.get():02d}:{self.var_start_m.get():02d}:{self.var_start_s.get():02d}"
        try:
            end_ms = int(self.var_end_ms.get())
        except (tk.TclError, ValueError):
            end_ms = 0
        summary = (
            f"نوع سهام: {self.var_stock_count.get()}  |  "
            f"شروع: {start}  |  "
            f"مدت: {format_duration_ms(end_ms)}"
        )
        if not self._running:
            self.lbl_status.config(text=summary)

    def _save_all(self) -> None:
        username = self.var_username.get().strip()
        password = self.var_password.get().strip()
        if not username or not password:
            messagebox.showwarning("خطا", "نام کاربری و رمز عبور را وارد کنید.")
            return

        try:
            end_ms = int(self.var_end_ms.get())
            if end_ms <= 0:
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showwarning("خطا", "مدت اتمام کار باید عدد مثبت (میلی‌ثانیه) باشد.")
            return

        save_env(username, password)
        save_config({
            "stock_count": self.var_stock_count.get(),
            "start_hour": self.var_start_h.get(),
            "start_minute": self.var_start_m.get(),
            "start_second": self.var_start_s.get(),
            "end_duration_ms": end_ms,
        })
        self._refresh_display_summary()
        messagebox.showinfo("ذخیره شد", "تنظیمات با موفقیت ذخیره شد.")

    def _toggle_run(self) -> None:
        if self._running:
            self._stop_run()
        else:
            self._start_run()

    def _start_run(self) -> None:
        username = self.var_username.get().strip()
        password = self.var_password.get().strip()
        if not username or not password:
            messagebox.showwarning("خطا", "ابتدا نام کاربری و رمز عبور را وارد کنید.")
            return

        try:
            end_ms = int(self.var_end_ms.get())
            if end_ms <= 0:
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showwarning("خطا", "مدت اتمام کار باید عدد مثبت (میلی‌ثانیه) باشد.")
            return

        self._save_all_silent()
        self._running = True
        self.btn_start.config(text="توقف")
        threading.Thread(target=self._run_worker, daemon=True).start()

    def _save_all_silent(self) -> None:
        save_env(self.var_username.get().strip(), self.var_password.get().strip())
        save_config({
            "stock_count": self.var_stock_count.get(),
            "start_hour": self.var_start_h.get(),
            "start_minute": self.var_start_m.get(),
            "start_second": self.var_start_s.get(),
            "end_duration_ms": int(self.var_end_ms.get()),
        })

    def _stop_run(self) -> None:
        self._running = False
        if self._process and self._process.poll() is None:
            self._process.terminate()
        self._process = None
        self._session_start = None
        self.btn_start.config(text="شروع")
        self.lbl_status.config(text="متوقف شد.")
        self.lbl_elapsed.config(text="زمان سپری‌شده: 00:00:00.000")

    def _wait_until_start(self) -> bool:
        target = datetime.now().replace(
            hour=self.var_start_h.get(),
            minute=self.var_start_m.get(),
            second=self.var_start_s.get(),
            microsecond=0,
        )
        now = datetime.now()
        if target <= now:
            target = target.replace(day=now.day)
            if target <= now:
                self.after(0, lambda: self.lbl_status.config(
                    text=f"زمان شروع ({target.strftime('%H:%M:%S')}) گذشته — اجرای فوری..."
                ))
                return True

        wait_sec = (target - now).total_seconds()
        self.after(0, lambda: self.lbl_status.config(
            text=f"منتظر شروع در {target.strftime('%H:%M:%S')} ({int(wait_sec)} ثانیه)..."
        ))

        while self._running and wait_sec > 0:
            time.sleep(min(1.0, wait_sec))
            now = datetime.now()
            wait_sec = (target - now).total_seconds()

        return self._running

    def _run_worker(self) -> None:
        if not self._wait_until_start():
            self.after(0, self._stop_run)
            return

        self._session_start = datetime.now()
        end_ms = int(self.var_end_ms.get())

        self.after(0, lambda: self.lbl_status.config(
            text=f"در حال اجرا — {self.var_stock_count.get()} نوع سهام | "
                 f"پایان پس از {format_duration_ms(end_ms)}"
        ))

        env = os.environ.copy()
        env["KEEP_OPEN_SECONDS"] = str(max(1, end_ms // 1000))

        try:
            self._process = subprocess.Popen(
                [sys.executable, str(MAIN_SCRIPT)],
                cwd=str(BASE_DIR),
                env=env,
            )
        except OSError as exc:
            self.after(0, lambda: messagebox.showerror("خطا", f"اجرای main.py ناموفق:\n{exc}"))
            self.after(0, self._stop_run)
            return

        deadline = time.time() + (end_ms / 1000.0)
        while self._running and time.time() < deadline:
            if self._process.poll() is not None:
                break
            time.sleep(0.2)

        if self._process and self._process.poll() is None:
            self._process.terminate()

        self.after(0, lambda: self.lbl_status.config(text="اتمام کار — مدت اجرا به پایان رسید."))
        self.after(0, self._stop_run)

    def _start_clock(self) -> None:
        self._tick()

    def _tick(self) -> None:
        now = datetime.now()
        ms = now.microsecond // 1000
        self.lbl_clock.config(text=now.strftime("%H:%M:%S") + f".{ms:03d}")

        if self._session_start and self._running:
            elapsed_ms = int((now - self._session_start).total_seconds() * 1000)
            self.lbl_elapsed.config(text=f"زمان سپری‌شده: {format_duration_ms(elapsed_ms)}")

        self._tick_job = self.after(50, self._tick)

    def destroy(self) -> None:
        self._running = False
        if self._process and self._process.poll() is None:
            self._process.terminate()
        if self._tick_job:
            self.after_cancel(self._tick_job)
        super().destroy()


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()

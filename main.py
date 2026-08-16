#!/usr/bin/env python3
"""
Shahr Bank (Exir Broker) — login and display only.

This script only opens the site, logs in, and keeps the browser visible.
It does not navigate menus, submit forms, or place orders.
"""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import (
    Page,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

BASE_URL = "https://shahr.exirbroker.com/exir/mainNew"
SCREENSHOTS_DIR = Path(__file__).resolve().parent / "screenshots"

SELECTORS = {
    "username": [
        "#userNameInput",
        'input.login-form-input[type="text"]',
        'input[name="username"]',
        "#username",
    ],
    "password": [
        'input[type="password"].keyboardInput',
        'input[type="password"]',
        "#password",
    ],
    "login_button": [
        "#btn-login",
        'button.rh-btn-login:has-text("ورود به سامانه")',
        'button[type="submit"]:has-text("ورود")',
    ],
    "captcha": [
        "#captchaText",
        'input[id*="captcha" i]',
        'img[src*="captcha" i]',
    ],
}


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def ensure_screenshots_dir() -> None:
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)


def take_screenshot(page: Page, label: str) -> Path:
    ensure_screenshots_dir()
    safe_label = "".join(c if c.isalnum() or c in "-_" else "_" for c in label)
    path = SCREENSHOTS_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{safe_label}.png"
    page.screenshot(path=str(path), full_page=True)
    log(f"Screenshot saved: {path}")
    return path


def find_first_visible(page: Page, selectors: list[str], timeout_ms: int = 5000):
    for selector in selectors:
        try:
            locator = page.locator(selector).first
            if locator.count() > 0 and locator.is_visible(timeout=timeout_ms):
                return locator, selector
        except PlaywrightTimeoutError:
            continue
        except Exception:
            continue
    return None, None


def wait_for_page_ready(page: Page, timeout_ms: int = 60000) -> None:
    page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
    try:
        page.wait_for_load_state("networkidle", timeout=timeout_ms)
    except PlaywrightTimeoutError:
        log("networkidle timeout — continuing (SPA may keep polling)")


def wait_for_captcha_input(page: Page, max_wait_seconds: int = 600) -> bool:
    captcha, sel = find_first_visible(page, SELECTORS["captcha"], timeout_ms=3000)
    if captcha is None:
        return True

    log(f"CAPTCHA detected ({sel}). Enter it manually in the browser.")
    take_screenshot(page, "captcha_waiting")
    start = time.time()
    while time.time() - start < max_wait_seconds:
        try:
            value = captcha.input_value().strip()
            if len(value) >= 3:
                log("CAPTCHA field filled — proceeding to login click.")
                return True
        except Exception:
            pass
        page.wait_for_timeout(1500)

    log("Timeout: CAPTCHA was not completed.")
    return False


def fill_credentials(page: Page, username: str, password: str) -> bool:
    user_loc, user_sel = find_first_visible(page, SELECTORS["username"], timeout_ms=30000)
    if user_loc is None:
        log("ERROR: Username field not found.")
        return False
    log(f"Username field found: {user_sel}")

    pwd_loc, pwd_sel = find_first_visible(page, SELECTORS["password"], timeout_ms=10000)
    if pwd_loc is None:
        log("ERROR: Password field not found.")
        return False
    log(f"Password field found: {pwd_sel}")

    user_loc.fill(username)
    pwd_loc.fill(password)
    log("Credentials filled (password not logged).")
    return True


def click_login(page: Page) -> bool:
    btn, sel = find_first_visible(page, SELECTORS["login_button"], timeout_ms=10000)
    if btn is None:
        log("ERROR: Login button not found.")
        return False
    log(f"Login button found: {sel}")
    btn.click()
    return True


def wait_for_post_login(page: Page, max_wait_seconds: int = 600) -> bool:
    log("Waiting for login redirect / OTP if required...")
    start = time.time()
    while time.time() - start < max_wait_seconds:
        url = page.url.lower()
        if "/login" not in url and "mainnew" in url.replace("-", ""):
            return True
        if is_login_success(page):
            return True
        otp_indicators = ['input[placeholder*="OTP"]', ':text("رمز یکبار")', ':text("کد یکبار")']
        for sel in otp_indicators:
            try:
                if page.locator(sel).first.is_visible(timeout=500):
                    log("OTP step detected — complete it manually in the browser.")
                    break
            except Exception:
                pass
        page.wait_for_timeout(2000)
    return is_login_success(page)


def is_login_success(page: Page) -> bool:
    url = page.url.lower()

    if "/exir/login" not in url and "/login" not in url.split("?")[0]:
        if "exir" in url or "mainnew" in url.replace("-", ""):
            return True

    if "/login" in url:
        pwd, _ = find_first_visible(page, SELECTORS["password"], timeout_ms=1500)
        if pwd is not None:
            return False

    for msg in ("اشتباه", "نامعتبر", "خطا در ورود"):
        try:
            err = page.locator(f':text("{msg}")').first
            if err.is_visible(timeout=500):
                log(f"Login error on page: {err.inner_text()[:200]}")
                return False
        except Exception:
            pass

    for sel in (':text("خروج")', ':text("پرتفو")', ':text("معاملات")', ':text("دیده")'):
        try:
            if page.locator(sel).first.is_visible(timeout=1500):
                return True
        except Exception:
            continue

    return "/login" not in url


def load_env() -> tuple[str, str, bool, int, int]:
    load_dotenv()
    username = os.getenv("SHAHR_USERNAME", "").strip()
    password = os.getenv("SHAHR_PASSWORD", "").strip()
    headless = os.getenv("HEADLESS", "false").lower() in ("1", "true", "yes")
    keep_open = int(os.getenv("KEEP_OPEN_SECONDS", "86400"))
    captcha_wait = int(os.getenv("CAPTCHA_WAIT_SECONDS", "600"))
    return username, password, headless, keep_open, captcha_wait


def main() -> int:
    username, password, headless, keep_open, captcha_wait = load_env()

    if not username or not password:
        log("ERROR: SHAHR_USERNAME and SHAHR_PASSWORD must be set in .env file.")
        log("Copy .env.example to .env and fill in your credentials.")
        return 1

    log("Starting Shahr Bank Exir — login and display only (no other actions)")
    log(f"Target: {BASE_URL}")

    with sync_playwright() as p:
        launch_args = {"headless": headless, "slow_mo": 100}
        try:
            browser = p.chromium.launch(channel="chrome", **launch_args)
        except Exception:
            browser = p.chromium.launch(**launch_args)
        context = browser.new_context(
            locale="fa-IR",
            viewport={"width": 1400, "height": 900},
        )
        page = context.new_page()
        page.set_default_timeout(60000)

        try:
            log("Opening login page...")
            page.goto(BASE_URL, wait_until="domcontentloaded")
            wait_for_page_ready(page)
            take_screenshot(page, "login_page_loaded")

            if not fill_credentials(page, username, password):
                take_screenshot(page, "login_fields_missing")
                return 1

            if not wait_for_captcha_input(page, max_wait_seconds=captcha_wait):
                log("ERROR: CAPTCHA not completed in time.")
                return 1

            if not click_login(page):
                return 1

            wait_for_page_ready(page)
            if not wait_for_post_login(page):
                log("ERROR: Login failed. Check username/password or complete CAPTCHA/OTP.")
                log(f"Current URL: {page.url}")
                log(f"Current title: {page.title()}")
                take_screenshot(page, "login_failed")
                return 1

            take_screenshot(page, "after_login_success")
            log("Login successful. Site is displayed — no further actions will be taken.")
            log(f"Current URL: {page.url}")
            log(f"Current title: {page.title()}")
            log(f"Browser will stay open for {keep_open} seconds. Press Ctrl+C to exit early.")

            try:
                page.wait_for_timeout(keep_open * 1000)
            except KeyboardInterrupt:
                log("Interrupted by user.")

        except PlaywrightTimeoutError as e:
            log(f"ERROR: Timeout — {e}")
            take_screenshot(page, "timeout_error")
            return 1
        except Exception as e:
            log(f"ERROR: {type(e).__name__}: {e}")
            try:
                take_screenshot(page, "unexpected_error")
            except Exception:
                pass
            return 1
        finally:
            browser.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())

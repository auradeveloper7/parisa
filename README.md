# Shahr Bank Exir — Login & Buy Page Viewer

Browser automation with **Playwright** for [Shahr Bank trading system](https://shahr.exirbroker.com/exir/mainNew).

> **Safety:** This tool **only logs in** and **opens the buy page for display**. It **never** submits, confirms, or sends any order.

## Requirements

- Python 3.9+
- Node.js is **not** required (Playwright bundles browsers)

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
python3 -m playwright install chromium
```

If browser download fails, the app falls back to **system Google Chrome** automatically.

### 2. Configure credentials

Copy the example env file and add your credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```env
SHAHR_USERNAME=your_username
SHAHR_PASSWORD=your_password
```

Optional:

```env
HEADLESS=false
KEEP_OPEN_SECONDS=300
CAPTCHA_WAIT_SECONDS=600
```

**Never commit `.env`** — it is listed in `.gitignore`.

## Run

```bash
python main.py
```

Use **visible browser** (`HEADLESS=false`) so you can enter CAPTCHA manually.

## What it does

1. Opens Chrome (visible by default)
2. Goes to `https://shahr.exirbroker.com/exir/mainNew` (redirects to login)
3. Fills username (`#userNameInput`) & password from `.env`
4. **Waits for you to enter CAPTCHA** (`#captchaText`) — never auto-filled
5. Clicks **ورود به سامانه** (`#btn-login`)
6. Waits for login / OTP if needed
7. Opens buy page via navigation links only — **never submits orders**
8. Keeps browser open for review

## Screenshots

Before each sensitive step, a screenshot is saved under:

```text
screenshots/
```

Paths are printed in the console.

## Login page selectors (verified)

| Field | Selector |
|--------|----------|
| Username | `#userNameInput` |
| Password | `input[type="password"]` |
| CAPTCHA | `#captchaText` (manual entry required) |
| Login button | `#btn-login` |

## CAPTCHA / OTP

If the site shows CAPTCHA or one-time password, the script **does not bypass** it. The browser stays open so you can complete the step manually.

## Troubleshooting

| Issue | Action |
|--------|--------|
| Missing `.env` | Copy `.env.example` → `.env` and set credentials |
| Login failed | Check credentials; complete CAPTCHA/OTP in browser |
| Buy page not found | Use open browser to navigate manually; report menu labels for selector updates |
| Timeout | Increase wait or check network / site availability |

## Security

- Credentials only in `.env` or environment variables
- Password is never printed to console or logs
- No API endpoints or guessed HTTP requests — browser automation only

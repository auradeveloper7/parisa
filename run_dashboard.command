#!/bin/bash
# Launch Trading Bot Panel with Homebrew Python (Tk 8.6+).
# Double-click this file on macOS, or run: ./run_dashboard.command

cd "$(dirname "$0")"

PYTHON=""
for candidate in \
  /opt/homebrew/bin/python3.12 \
  /usr/local/bin/python3.12 \
  python3.12 \
  python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    ver=$("$candidate" -c "import tkinter as tk; print(tk.TkVersion)" 2>/dev/null || echo "0")
    if awk "BEGIN {exit !($ver >= 8.6)}"; then
      PYTHON="$candidate"
      break
    fi
  fi
done

if [ -z "$PYTHON" ]; then
  osascript -e 'display dialog "Python با Tk 8.6+ پیدا نشد.\n\nنصب:\nbrew install python@3.12 python-tk@3.12" buttons {"OK"} default button 1 with icon stop'
  exit 1
fi

pkill -f "Python dashboard.py" 2>/dev/null || true
exec "$PYTHON" dashboard.py

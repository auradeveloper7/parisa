"""
Constants, theme, and sample data for the trading panel UI.
No broker or browser imports — bot layer reads/writes config separately later.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# --- Bot / panel status (shared with future bot controller) ---

STATUS_IDLE = "IDLE"
STATUS_READY = "READY"
STATUS_RUNNING = "RUNNING"
STATUS_STOPPED = "STOPPED"
STATUS_COMPLETED = "COMPLETED"

ALL_STATUSES: tuple[str, ...] = (
    STATUS_IDLE,
    STATUS_READY,
    STATUS_RUNNING,
    STATUS_STOPPED,
    STATUS_COMPLETED,
)

# Sample buy types for dropdown
BUY_TYPE_OPTIONS: tuple[str, ...] = (
    "Market Buy",
    "Limit Buy",
    "Best Limit Buy",
    "Conditional Buy",
    "سفارش خرید بازار",
    "سفارش خرید محدود",
)

STATUS_COLORS: dict[str, str] = {
    STATUS_IDLE: "#8b949e",
    STATUS_READY: "#58a6ff",
    STATUS_RUNNING: "#3fb950",
    STATUS_STOPPED: "#f85149",
    STATUS_COMPLETED: "#a371f7",
}

THEME: dict[str, str] = {
    "bg": "#0d1117",
    "surface": "#161b22",
    "surface_alt": "#21262d",
    "border": "#30363d",
    "text": "#e6edf3",
    "text_muted": "#8b949e",
    "accent": "#58a6ff",
    "accent_green": "#3fb950",
    "accent_red": "#f85149",
    "accent_yellow": "#d29922",
    "header_bg": "#010409",
}

FONT_FALLBACKS: dict[str, tuple[str, ...]] = {
    "ui": ("Helvetica Neue", "SF Pro Text", "Segoe UI", "Tahoma", "Arial"),
    "mono": ("Menlo", "SF Mono", "Consolas", "Courier"),
}


def pick_font(family_key: str, size: int, weight: str = "normal") -> tuple[str, int] | tuple[str, int, str]:
    family = FONT_FALLBACKS.get(family_key, ("Arial",))[0]
    return (family, size, weight) if weight != "normal" else (family, size)


@dataclass
class TimeParts:
    hour: int = 9
    minute: int = 30
    second: int = 15
    millisecond: int = 0

    def formatted(self) -> str:
        return f"{self.hour:02d}:{self.minute:02d}:{self.second:02d}.{self.millisecond:03d}"

    def to_dict(self) -> dict[str, int]:
        return {
            "hour": self.hour,
            "minute": self.minute,
            "second": self.second,
            "millisecond": self.millisecond,
        }

    @classmethod
    def from_dict(cls, data: dict) -> TimeParts:
        return cls(
            hour=int(data.get("hour", 9)),
            minute=int(data.get("minute", 0)),
            second=int(data.get("second", 0)),
            millisecond=int(data.get("millisecond", 0)),
        )


@dataclass
class PanelDefaults:
    username: str = ""
    password: str = ""
    buy_type: str = BUY_TYPE_OPTIONS[0]
    buy_count: int = 1
    start: TimeParts = field(default_factory=lambda: TimeParts(9, 30, 15, 250))
    end: TimeParts = field(default_factory=lambda: TimeParts(9, 31, 20, 500))
    status: str = STATUS_IDLE

DEFAULTS = PanelDefaults()

CONFIG_FILENAME = "panel_config.json"

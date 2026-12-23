"""Constants and shared validators for workspaces, categories, and trackers (ARD-03, ARD-14)."""

import re

RESERVED_CORE_SLUGS: frozenset[str] = frozenset(
    {
        "calendar",
        "daily",
        "analytics",
        "trackers",
        "scoring",
        "settings",
        "vault",
        "telemetry",
        "login",
        "setup",
        "forgot-password",
        "reset-password",
        "w",
        "api",
        "health",
        "new",
    }
)

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

ALLOWED_COLOR_TOKENS: frozenset[str] = frozenset(
    {
        "indigo",
        "emerald",
        "amber",
        "rose",
        "sky",
        "slate",
        "violet",
        "teal",
        "orange",
        "cyan",
        "pink",
        "lime",
    }
)

ALLOWED_ICONS: frozenset[str] = frozenset(
    {
        "activity",
        "award",
        "bar-chart-3",
        "book-open",
        "brain",
        "briefcase",
        "calendar",
        "check-square",
        "clock",
        "code",
        "compass",
        "droplets",
        "dumbbell",
        "flame",
        "folder",
        "heart",
        "home",
        "layers",
        "leaf",
        "list-checks",
        "moon",
        "music",
        "notebook",
        "pen-tool",
        "piggy-bank",
        "repeat",
        "shield",
        "smartphone",
        "sparkles",
        "star",
        "sun",
        "tag",
        "target",
        "timer",
        "trending-up",
        "trophy",
        "utensils",
        "wallet",
        "zap",
    }
)


def normalize_slug(value: str) -> str:
    return value.strip().lower()


def is_valid_color_token(value: str) -> bool:
    return value in ALLOWED_COLOR_TOKENS or bool(HEX_COLOR_RE.match(value))


def is_valid_icon(value: str) -> bool:
    return value in ALLOWED_ICONS

"""Application settings: paths, defaults and values loaded from ``.env``.

This is the only module that reads environment variables. Every value is
validated; an invalid value falls back to its default and is reported through
``Settings.warnings`` so the UI can tell the user (nothing is printed here).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Mapping

from dotenv import load_dotenv

from core.strings import DEFAULT_LANG, available_languages

APP_NAME = "Infra Copilot CLI"
APP_VERSION = "1.0.0"

# --- Paths -------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"
OUTPUTS_DIR = BASE_DIR / "outputs"
SAMPLES_DIR = BASE_DIR / "samples"
PS_SCRIPTS_DIR = BASE_DIR / "diagnostics" / "ps_scripts"
LOG_FILE = OUTPUTS_DIR / "app.log"

# --- Defaults (the model name is defined here and nowhere else) -----------------
DEFAULT_MODEL = "gemini-3.8-flash"
DEFAULT_CRITICAL_SERVICES: tuple[str, ...] = (
    "EventLog",
    "Dnscache",
    "W32Time",
    "Winmgmt",
    "LanmanServer",
)
# Values that mean "the user has not filled in a real key yet".
PLACEHOLDER_API_KEYS = frozenset({"", "your_gemini_api_key_here", "changeme"})

# --- Fixed limits (not configurable through .env) -------------------------------
AI_MAX_ATTEMPTS = 3
AI_RETRY_BASE_DELAY_S = 1.5
LOG_MAX_LOAD_BYTES = 50 * 1024 * 1024  # never hold more than this in memory at once

_TRUE_VALUES = frozenset({"1", "true", "yes", "y", "on"})
_FALSE_VALUES = frozenset({"0", "false", "no", "n", "off"})


@dataclass
class RuntimeState:
    """Flags decided at start-up from the command line (not from ``.env``)."""

    debug: bool = False


RUNTIME = RuntimeState()


def is_debug() -> bool:
    """Return True when the application was started with ``--debug``."""
    return RUNTIME.debug


@dataclass(frozen=True)
class ConfigWarning:
    """An invalid ``.env`` value that was replaced by its default."""

    name: str
    raw: str
    fallback: str


@dataclass(frozen=True)
class Settings:
    """Immutable, validated application settings."""

    gemini_api_key: str = field(repr=False)  # secret: never shown in repr/logs
    gemini_model: str
    ui_lang: str
    ai_timeout_s: int
    ai_temperature: float
    cpu_threshold: int
    ram_threshold: int
    disk_threshold: int
    critical_services: tuple[str, ...]
    ps_timeout_s: int
    log_bruteforce_threshold: int
    log_bruteforce_window_s: int
    log_flap_threshold: int
    log_burst_threshold: int
    log_ai_token_budget: int
    log_mask_ips: bool
    warnings: tuple[ConfigWarning, ...] = ()

    @property
    def has_api_key(self) -> bool:
        """True when a real (non-placeholder) API key is configured."""
        return self.gemini_api_key.strip().lower() not in PLACEHOLDER_API_KEYS


def _read_int(
    env: Mapping[str, str],
    name: str,
    default: int,
    low: int,
    high: int,
    warnings: list[ConfigWarning],
) -> int:
    """Read an integer in ``[low, high]`` or fall back to ``default``."""
    raw = env.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        warnings.append(ConfigWarning(name, raw, str(default)))
        return default
    if not low <= value <= high:
        warnings.append(ConfigWarning(name, raw, str(default)))
        return default
    return value


def _read_float(
    env: Mapping[str, str],
    name: str,
    default: float,
    low: float,
    high: float,
    warnings: list[ConfigWarning],
) -> float:
    """Read a float in ``[low, high]`` (comma decimals accepted) or use ``default``."""
    raw = env.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip().replace(",", "."))
    except ValueError:
        warnings.append(ConfigWarning(name, raw, str(default)))
        return default
    if not low <= value <= high:
        warnings.append(ConfigWarning(name, raw, str(default)))
        return default
    return value


def _read_bool(
    env: Mapping[str, str],
    name: str,
    default: bool,
    warnings: list[ConfigWarning],
) -> bool:
    """Read a boolean (true/false, yes/no, 1/0, on/off) or use ``default``."""
    raw = env.get(name)
    if raw is None or not raw.strip():
        return default
    lowered = raw.strip().lower()
    if lowered in _TRUE_VALUES:
        return True
    if lowered in _FALSE_VALUES:
        return False
    warnings.append(ConfigWarning(name, raw, str(default).lower()))
    return default


def _read_lang(env: Mapping[str, str], warnings: list[ConfigWarning]) -> str:
    """Read ``UI_LANG`` and keep it only if a string table exists for it."""
    raw = env.get("UI_LANG")
    if raw is None or not raw.strip():
        return DEFAULT_LANG
    lowered = raw.strip().lower()
    if lowered in available_languages():
        return lowered
    warnings.append(ConfigWarning("UI_LANG", raw, DEFAULT_LANG))
    return DEFAULT_LANG


def _read_list(env: Mapping[str, str], name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    """Read a comma-separated list, dropping empty items and duplicates."""
    raw = env.get(name)
    if raw is None or not raw.strip():
        return default
    items: list[str] = []
    for part in raw.split(","):
        item = part.strip()
        if item and item not in items:
            items.append(item)
    return tuple(items) if items else default


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build a :class:`Settings` object.

    With ``env=None`` the real ``.env`` file is loaded (and wins over variables
    inherited from the system environment, for predictable behaviour). Passing
    a mapping skips the file entirely, which keeps tests hermetic.
    """
    if env is None:
        load_dotenv(ENV_FILE, override=True)
        source: Mapping[str, str] = os.environ
    else:
        source = env

    warnings: list[ConfigWarning] = []
    model = source.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL

    return Settings(
        gemini_api_key=source.get("GEMINI_API_KEY", "").strip(),
        gemini_model=model,
        ui_lang=_read_lang(source, warnings),
        ai_timeout_s=_read_int(source, "AI_TIMEOUT_SECONDS", 60, 5, 600, warnings),
        ai_temperature=_read_float(source, "AI_TEMPERATURE", 0.2, 0.0, 2.0, warnings),
        cpu_threshold=_read_int(source, "THRESHOLD_CPU_PERCENT", 90, 1, 100, warnings),
        ram_threshold=_read_int(source, "THRESHOLD_RAM_PERCENT", 90, 1, 100, warnings),
        disk_threshold=_read_int(source, "THRESHOLD_DISK_PERCENT", 90, 1, 100, warnings),
        critical_services=_read_list(source, "CRITICAL_SERVICES", DEFAULT_CRITICAL_SERVICES),
        ps_timeout_s=_read_int(source, "PS_TIMEOUT_SECONDS", 60, 5, 600, warnings),
        log_bruteforce_threshold=_read_int(source, "LOG_BRUTEFORCE_THRESHOLD", 5, 2, 10_000, warnings),
        log_bruteforce_window_s=_read_int(source, "LOG_BRUTEFORCE_WINDOW_SECONDS", 300, 10, 86_400, warnings),
        log_flap_threshold=_read_int(source, "LOG_FLAP_THRESHOLD", 4, 2, 10_000, warnings),
        log_burst_threshold=_read_int(source, "LOG_BURST_THRESHOLD", 10, 2, 100_000, warnings),
        log_ai_token_budget=_read_int(source, "LOG_AI_TOKEN_BUDGET", 24_000, 1_000, 200_000, warnings),
        log_mask_ips=_read_bool(source, "LOG_MASK_IPS", False, warnings),
        warnings=tuple(warnings),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings (loaded once per process)."""
    return load_settings()


def reload_settings() -> Settings:
    """Drop the cache and reload settings from ``.env``."""
    get_settings.cache_clear()
    return get_settings()

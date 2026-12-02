"""Small shared helpers: platform detection, output paths and logging setup."""

from __future__ import annotations

import logging
import os
import platform
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Iterable

from core.settings import LOG_FILE, OUTPUTS_DIR

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_LOG_MAX_BYTES = 1_000_000
_LOG_BACKUPS = 3
_HANDLER_TAG = "_smart_it_handler"
# Third-party loggers can echo request details: keep them quiet, even in --debug.
_NOISY_LOGGERS = ("httpx", "httpcore", "urllib3", "google_genai", "google.auth", "asyncio")
_MIN_SECRET_LENGTH = 8


def is_windows() -> bool:
    """Return True when running on Windows."""
    return sys.platform == "win32"


def is_admin() -> bool:
    """Return True when the process has administrator (Windows) or root rights."""
    try:
        if sys.platform == "win32":
            import ctypes

            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        return os.geteuid() == 0
    except (AttributeError, OSError):
        return False


def os_label() -> str:
    """Return a short human-readable OS name, e.g. ``Windows 11``."""
    if sys.platform == "win32":
        build = sys.getwindowsversion().build
        return "Windows 11" if build >= 22000 else f"Windows {platform.release()}"
    return f"{platform.system()} {platform.release()}".strip()


def configure_stdio() -> None:
    """Make stdout/stderr tolerant to unencodable characters (never crash on print)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(errors="replace")
            except (OSError, ValueError):
                continue


def ensure_dir(path: Path) -> Path:
    """Create ``path`` (and parents) if needed and return it. Raises ``OSError``."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def timestamped_output_path(
    prefix: str,
    extension: str,
    directory: Path | None = None,
    now: datetime | None = None,
) -> Path:
    """Return a fresh ``<dir>/<prefix>_YYYYMMDD_HHMMSS.<ext>`` path.

    The directory is created on demand. If the file already exists (two saves
    in the same second) a numeric suffix is appended instead of overwriting.
    """
    target_dir = ensure_dir(directory if directory is not None else OUTPUTS_DIR)
    stamp = (now or datetime.now()).strftime("%Y%m%d_%H%M%S")
    ext = extension.lstrip(".")
    candidate = target_dir / f"{prefix}_{stamp}.{ext}"
    counter = 1
    while candidate.exists():
        candidate = target_dir / f"{prefix}_{stamp}_{counter}.{ext}"
        counter += 1
    return candidate


class RedactingFormatter(logging.Formatter):
    """Log formatter that masks known secrets (e.g. the API key) in the final text."""

    def __init__(self, fmt: str, secrets: Iterable[str] = ()) -> None:
        super().__init__(fmt)
        self._secrets = tuple(s for s in secrets if len(s) >= _MIN_SECRET_LENGTH)

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        for secret in self._secrets:
            text = text.replace(secret, "***")
        return text


def setup_logging(
    debug: bool = False,
    secrets: Iterable[str] = (),
    log_file: Path = LOG_FILE,
) -> Path | None:
    """Send logs to ``outputs/app.log`` only (the console stays clean).

    DEBUG level is used only when ``debug`` is True, otherwise INFO. Returns the
    log file path, or ``None`` if the file cannot be created (logging is then
    silently disabled rather than crashing the application).
    """
    root = logging.getLogger()
    for existing in list(root.handlers):
        if getattr(existing, _HANDLER_TAG, False):
            root.removeHandler(existing)
            existing.close()

    level = logging.DEBUG if debug else logging.INFO
    root.setLevel(level)
    for name in _NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)

    handler: logging.Handler
    result: Path | None
    try:
        ensure_dir(log_file.parent)
        handler = RotatingFileHandler(
            log_file, maxBytes=_LOG_MAX_BYTES, backupCount=_LOG_BACKUPS, encoding="utf-8"
        )
        result = log_file
    except OSError:
        handler = logging.NullHandler()
        result = None

    handler.setLevel(level)
    handler.setFormatter(RedactingFormatter(_LOG_FORMAT, secrets))
    setattr(handler, _HANDLER_TAG, True)
    root.addHandler(handler)
    return result

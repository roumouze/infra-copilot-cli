"""Tests for shared helpers (paths, log redaction, platform helpers)."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from core.utils import (
    RedactingFormatter,
    is_admin,
    os_label,
    setup_logging,
    timestamped_output_path,
)

NOW = datetime(2026, 11, 30, 9, 5, 7)


def test_timestamped_path_creates_directory_and_formats_name(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "outputs"
    path = timestamped_output_path("cisco_config", "txt", directory=target, now=NOW)
    assert target.is_dir()
    assert path == target / "cisco_config_20261130_090507.txt"


def test_timestamped_path_never_overwrites(tmp_path: Path) -> None:
    first = timestamped_output_path("report", ".md", directory=tmp_path, now=NOW)
    first.write_text("x", encoding="utf-8")
    second = timestamped_output_path("report", "md", directory=tmp_path, now=NOW)
    assert second.name == "report_20261130_090507_1.md"


def test_redacting_formatter_masks_secret() -> None:
    secret = "AIzaSyDUMMYSECRET123"
    formatter = RedactingFormatter("%(message)s", secrets=[secret])
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "key=%s", (secret,), None)
    output = formatter.format(record)
    assert secret not in output and "***" in output


def test_redacting_formatter_ignores_too_short_secrets() -> None:
    formatter = RedactingFormatter("%(message)s", secrets=["abc"])
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "abc stays", (), None)
    assert formatter.format(record) == "abc stays"


def test_setup_logging_writes_redacted_file(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "app.log"
    root = logging.getLogger()
    previous_level = root.level
    try:
        result = setup_logging(debug=True, secrets=["SECRET-VALUE-123"], log_file=log_file)
        assert result == log_file
        logging.getLogger("tests").debug("token=SECRET-VALUE-123")
        for handler in root.handlers:
            handler.flush()
        content = log_file.read_text(encoding="utf-8")
        assert "token=***" in content and "SECRET-VALUE-123" not in content
    finally:
        for handler in list(root.handlers):
            if getattr(handler, "_smart_it_handler", False):
                root.removeHandler(handler)
                handler.close()
        root.setLevel(previous_level)


def test_platform_helpers_return_sane_values() -> None:
    assert isinstance(is_admin(), bool)
    assert os_label().strip()

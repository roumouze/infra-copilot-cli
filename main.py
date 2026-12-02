"""Smart IT Infrastructure Assistant - entry point.

Usage:
    python main.py            # interactive menu
    python main.py --debug    # verbose log file + full Python errors on screen

To add a module: create a file exposing ``run()``, add a label to
``core/strings.py`` and add one ``MenuEntry`` to ``build_menu()`` below.
"""

from __future__ import annotations

import argparse
import importlib
import logging
import sys
from dataclasses import dataclass
from typing import Callable, Sequence

try:
    from rich.align import Align
    from rich.console import Group
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text

    from core import ui
    from core.settings import (
        APP_NAME,
        APP_VERSION,
        ENV_FILE,
        LOG_FILE,
        OUTPUTS_DIR,
        RUNTIME,
        Settings,
        get_settings,
    )
    from core.strings import t
    from core.utils import configure_stdio, is_admin, os_label, setup_logging
except ModuleNotFoundError as exc:  # bootstrap guard: dependencies not installed yet
    from core.strings import BOOTSTRAP_MISSING_DEPENDENCY

    sys.stderr.write(BOOTSTRAP_MISSING_DEPENDENCY.format(name=exc.name or "?") + "\n")
    raise SystemExit(1) from exc

logger = logging.getLogger(__name__)

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_USAGE = 2
EXIT_INTERRUPTED = 130

EXIT_KEY = "0"


@dataclass(frozen=True)
class MenuEntry:
    """One line of the main menu. ``handler=None`` means "leave the program"."""

    key: str
    label_key: str
    handler: Callable[[], None] | None


def lazy_module(module_path: str, label_key: str, entry_point: str = "run") -> Callable[[], None]:
    """Return a handler that imports ``module_path`` only when it is selected.

    If the module file does not exist yet, a friendly notice is shown instead
    of crashing. Any other import problem (e.g. a missing dependency) is
    re-raised and reported by :func:`execute_entry`.
    """

    def runner() -> None:
        try:
            module = importlib.import_module(module_path)
        except ModuleNotFoundError as exc:
            if exc.name != module_path:
                raise
            logger.warning("Module %s is not available", module_path)
            ui.print_warning(t("module_not_ready", name=t(label_key)))
            return
        getattr(module, entry_point)()

    return runner


def build_menu() -> list[MenuEntry]:
    """Declare the main menu (the only place to edit to register a module)."""
    return [
        MenuEntry("1", "menu_config", lazy_module("core.config_generator", "menu_config")),
        MenuEntry("2", "menu_logs", lazy_module("diagnostics.log_analyzer", "menu_logs")),
        MenuEntry("3", "menu_health", lazy_module("diagnostics.ps_bridge", "menu_health")),
        MenuEntry("4", "menu_settings", show_settings_help),
        MenuEntry(EXIT_KEY, "menu_exit", None),
    ]


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(prog="main.py", description=t("arg_description"))
    parser.add_argument("--debug", action="store_true", help=t("arg_debug_help"))
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {APP_VERSION}")
    return parser.parse_args(argv)


def build_banner() -> Panel:
    """Build the application header panel."""
    body = Group(
        Text(APP_NAME, style="it.accent", justify="center"),
        Text(t("app_subtitle"), style="it.muted", justify="center"),
        Text(f"v{APP_VERSION}", style="it.muted", justify="center"),
    )
    return Panel(body, border_style="it.info", padding=(1, 4))


def _append_field(line: Text, label: str, value: str, value_style: str, first: bool = False) -> None:
    """Append ``label: value`` to the status line."""
    if not first:
        line.append("  │  ", style="it.muted")
    line.append(f"{label}: ", style="it.muted")
    line.append(value, style=value_style)


def build_status_line(settings: Settings) -> Text:
    """Build the one-line status: model, API key, OS, admin rights."""
    admin = is_admin()
    line = Text(justify="center")
    _append_field(line, t("status_model"), settings.gemini_model, "it.info", first=True)
    _append_field(
        line,
        t("status_api_key"),
        t("key_ok") if settings.has_api_key else t("key_missing"),
        "it.ok" if settings.has_api_key else "it.error",
    )
    _append_field(line, t("status_os"), os_label(), "it.info")
    _append_field(
        line,
        t("status_admin"),
        t("value_yes") if admin else t("value_no"),
        "it.ok" if admin else "it.warn",
    )
    return line


def render_home(settings: Settings) -> None:
    """Clear the screen and draw banner, status line and configuration notices."""
    if ui.console.is_terminal:
        ui.console.clear()
    ui.console.print(build_banner())
    ui.console.print(Align.center(build_status_line(settings)))
    ui.console.print()
    for item in settings.warnings:
        ui.print_warning(t("config_invalid_value", name=item.name, value=item.raw, default=item.fallback))
    if not settings.has_api_key:
        ui.print_warning(t("api_key_hint"))


def show_settings_help() -> None:
    """Display the effective settings (never the API key) and the help text."""
    settings = get_settings()
    rows: list[tuple[str, str]] = [
        (t("setting_api_key"), t("key_ok") if settings.has_api_key else t("key_missing")),
        (t("setting_model"), settings.gemini_model),
        (t("setting_lang"), settings.ui_lang),
        (t("setting_ai_timeout"), str(settings.ai_timeout_s)),
        (t("setting_ai_temperature"), str(settings.ai_temperature)),
        (t("setting_cpu"), str(settings.cpu_threshold)),
        (t("setting_ram"), str(settings.ram_threshold)),
        (t("setting_disk"), str(settings.disk_threshold)),
        (t("setting_services"), ", ".join(settings.critical_services)),
        (t("setting_ps_timeout"), str(settings.ps_timeout_s)),
        (t("setting_outputs"), str(OUTPUTS_DIR)),
        (t("setting_log_file"), str(LOG_FILE)),
        (t("setting_env_file"), f"{ENV_FILE} — {t('env_found') if ENV_FILE.is_file() else t('env_missing')}"),
    ]
    table = Table(
        title=t("settings_title"),
        title_style="it.accent",
        header_style="it.accent",
        border_style="it.muted",
    )
    table.add_column(t("settings_col_name"), style="it.info", no_wrap=True)
    table.add_column(t("settings_col_value"), overflow="fold")
    for label, value in rows:
        table.add_row(label, Text(value))
    ui.console.print(table)
    ui.console.print(
        Panel(Text(t("help_body")), title=t("help_title"), title_align="left", border_style="it.info")
    )


def execute_entry(entry: MenuEntry) -> None:
    """Run a menu handler; never let an unexpected error show a raw traceback."""
    if entry.handler is None:
        return
    logger.info("Menu entry selected: %s", entry.key)
    try:
        entry.handler()
    except ImportError as exc:
        logger.exception("Import failure while running menu entry %s", entry.key)
        ui.print_error(t("missing_dependency", name=exc.name or str(exc)))
        ui.show_debug_traceback()
    except Exception:  # noqa: BLE001 - last-resort guard so the menu always survives
        logger.exception("Unhandled error in menu entry %s", entry.key)
        ui.print_error(t("unexpected_error", log_file=str(LOG_FILE)))
        ui.show_debug_traceback()


def run_menu_loop(settings: Settings) -> None:
    """Show the main menu until the user chooses Exit."""
    entries = build_menu()
    by_key = {entry.key: entry for entry in entries}
    choices = [(f"[{entry.key}] {t(entry.label_key)}", entry.key) for entry in entries]
    while True:
        render_home(settings)
        chosen = ui.select(t("menu_prompt"), choices, instruction=t("menu_hint"))
        entry = by_key.get(chosen)
        if entry is None or entry.handler is None:
            if entry is None:
                continue
            return
        execute_entry(entry)
        ui.pause()


def main(argv: Sequence[str] | None = None) -> int:
    """Program entry point. Returns the process exit code."""
    configure_stdio()
    args = parse_args(argv)
    RUNTIME.debug = bool(args.debug)
    settings = get_settings()
    setup_logging(debug=RUNTIME.debug, secrets=[settings.gemini_api_key])
    logger.info("Starting %s v%s (debug=%s, model=%s)", APP_NAME, APP_VERSION, RUNTIME.debug, settings.gemini_model)
    for item in settings.warnings:
        logger.warning("Invalid .env value for %s; default %s used", item.name, item.fallback)

    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        ui.print_error(t("non_interactive"))
        return EXIT_USAGE

    try:
        run_menu_loop(settings)
    except (KeyboardInterrupt, EOFError):
        ui.console.print()
        ui.print_info(t("interrupted"))
        logger.info("Interrupted by the user")
        return EXIT_INTERRUPTED
    except Exception as exc:  # noqa: BLE001 - never show a raw traceback to the user
        logger.exception("Fatal error in the main loop")
        if type(exc).__name__ == "NoConsoleScreenBufferError":
            ui.print_error(t("non_interactive"))
        else:
            ui.print_error(t("unexpected_error", log_file=str(LOG_FILE)))
            ui.show_debug_traceback()
        return EXIT_ERROR

    ui.print_info(t("goodbye"))
    logger.info("Normal exit")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())

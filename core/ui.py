"""Shared UI toolkit: one Rich console, one colour theme, thin prompt helpers.

Every module imports ``console`` from here so colours and behaviour stay
consistent across the whole application.
"""

from __future__ import annotations

from typing import Sequence, TypeVar

import questionary
from rich.console import Console
from rich.text import Text
from rich.theme import Theme

from core.settings import is_debug
from core.strings import t

T = TypeVar("T")

THEME = Theme(
    {
        "it.accent": "bold cyan",
        "it.info": "cyan",
        "it.ok": "bold green",
        "it.warn": "yellow",
        "it.error": "bold red",
        "it.muted": "dim",
    }
)

console = Console(theme=THEME, highlight=False)

QUESTIONARY_STYLE = questionary.Style(
    [
        ("qmark", "fg:#00bcd4 bold"),
        ("question", "bold"),
        ("answer", "fg:#00e676 bold"),
        ("pointer", "fg:#00bcd4 bold"),
        ("highlighted", "fg:#00bcd4 bold"),
        ("selected", "fg:#00e676"),
        ("instruction", "fg:#888888"),
        ("disabled", "fg:#858585 italic"),
    ]
)


def print_info(message: str) -> None:
    """Print an informational line (cyan)."""
    console.print(Text(message, style="it.info"))


def print_success(message: str) -> None:
    """Print a success line (green)."""
    console.print(Text(f"✔ {message}", style="it.ok"))


def print_warning(message: str) -> None:
    """Print a warning line (yellow)."""
    console.print(Text(f"⚠ {message}", style="it.warn"))


def print_error(message: str) -> None:
    """Print an error line (red)."""
    console.print(Text(f"✘ {message}", style="it.error"))


def show_debug_traceback() -> None:
    """Print the active exception's traceback, only when ``--debug`` is on.

    Call it from inside an ``except`` block.
    """
    if is_debug():
        console.print_exception(show_locals=False)


def select(
    message: str,
    choices: Sequence[tuple[str, T]],
    instruction: str | None = None,
) -> T:
    """Arrow-key menu. ``choices`` is a sequence of ``(title, value)`` pairs.

    Ctrl+C propagates as ``KeyboardInterrupt`` so the caller (ultimately
    ``main``) can exit cleanly.
    """
    q_choices = [questionary.Choice(title=title, value=value) for title, value in choices]
    question = questionary.select(
        message,
        choices=q_choices,
        style=QUESTIONARY_STYLE,
        qmark="›",
        instruction=instruction,
    )
    return question.unsafe_ask()


def pause() -> None:
    """Wait for Enter before returning to the menu."""
    console.print()
    console.input(Text(t("press_enter"), style="it.muted"))

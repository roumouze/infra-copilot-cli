"""Tests for the centralised FR/EN string tables."""

from __future__ import annotations

import string

import pytest

from core import strings


def _placeholders(template: str) -> set[str]:
    return {field for _, field, _, _ in string.Formatter().parse(template) if field}


def test_fr_and_en_define_the_same_keys() -> None:
    assert set(strings.STRINGS["fr"]) == set(strings.STRINGS["en"])


def test_placeholders_match_between_languages() -> None:
    for key, fr_text in strings.STRINGS["fr"].items():
        assert _placeholders(fr_text) == _placeholders(strings.STRINGS["en"][key]), key


def test_no_empty_strings() -> None:
    for lang, table in strings.STRINGS.items():
        for key, text in table.items():
            assert text.strip(), f"{lang}:{key} is empty"


def test_t_returns_key_when_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(strings, "_active_language", lambda: "en")
    assert strings.t("does_not_exist") == "does_not_exist"


def test_t_formats_placeholders(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(strings, "_active_language", lambda: "en")
    assert "foo" in strings.t("module_not_ready", name="foo")


def test_t_survives_missing_placeholder(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(strings, "_active_language", lambda: "fr")
    assert strings.t("module_not_ready", wrong="x")  # no KeyError


def test_t_uses_selected_language(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(strings, "_active_language", lambda: "fr")
    fr = strings.t("menu_exit")
    monkeypatch.setattr(strings, "_active_language", lambda: "en")
    assert strings.t("menu_exit") != fr

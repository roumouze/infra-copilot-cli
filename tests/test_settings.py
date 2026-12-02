"""Tests for settings loading and validation (hermetic: no real .env is read)."""

from __future__ import annotations

from core.settings import DEFAULT_CRITICAL_SERVICES, DEFAULT_MODEL, load_settings


def test_defaults_without_env() -> None:
    s = load_settings(env={})
    assert s.gemini_model == DEFAULT_MODEL
    assert s.ui_lang == "fr"
    assert s.ai_temperature == 0.2
    assert (s.cpu_threshold, s.ram_threshold, s.disk_threshold) == (90, 90, 90)
    assert s.critical_services == DEFAULT_CRITICAL_SERVICES
    assert s.ps_timeout_s == 60
    assert not s.has_api_key
    assert s.warnings == ()


def test_model_comes_from_env() -> None:
    assert load_settings(env={"GEMINI_MODEL": "gemini-test"}).gemini_model == "gemini-test"


def test_placeholder_api_key_is_treated_as_missing() -> None:
    assert not load_settings(env={"GEMINI_API_KEY": "your_gemini_api_key_here"}).has_api_key
    assert not load_settings(env={"GEMINI_API_KEY": "   "}).has_api_key


def test_real_api_key_is_detected() -> None:
    assert load_settings(env={"GEMINI_API_KEY": "AIzaSyExample1234567890"}).has_api_key


def test_repr_never_leaks_the_api_key() -> None:
    secret = "AIzaSyExample1234567890"
    assert secret not in repr(load_settings(env={"GEMINI_API_KEY": secret}))


def test_invalid_numbers_fall_back_and_warn() -> None:
    s = load_settings(env={"THRESHOLD_CPU_PERCENT": "abc", "THRESHOLD_RAM_PERCENT": "150"})
    assert s.cpu_threshold == 90
    assert s.ram_threshold == 90
    assert {w.name for w in s.warnings} == {"THRESHOLD_CPU_PERCENT", "THRESHOLD_RAM_PERCENT"}


def test_valid_numbers_are_applied() -> None:
    s = load_settings(env={"THRESHOLD_DISK_PERCENT": "75", "AI_TIMEOUT_SECONDS": "30"})
    assert s.disk_threshold == 75
    assert s.ai_timeout_s == 30


def test_float_accepts_comma_decimal() -> None:
    assert load_settings(env={"AI_TEMPERATURE": "0,5"}).ai_temperature == 0.5


def test_unsupported_language_falls_back_to_french() -> None:
    s = load_settings(env={"UI_LANG": "de"})
    assert s.ui_lang == "fr"
    assert s.warnings[0].name == "UI_LANG"


def test_english_language_is_accepted_case_insensitively() -> None:
    assert load_settings(env={"UI_LANG": " EN "}).ui_lang == "en"


def test_critical_services_parsing_dedups_and_strips() -> None:
    s = load_settings(env={"CRITICAL_SERVICES": " Spooler, ,EventLog,Spooler "})
    assert s.critical_services == ("Spooler", "EventLog")


def test_empty_critical_services_uses_defaults() -> None:
    assert load_settings(env={"CRITICAL_SERVICES": " , "}).critical_services == DEFAULT_CRITICAL_SERVICES


def test_boolean_parsing() -> None:
    assert load_settings(env={"LOG_MASK_IPS": "YES"}).log_mask_ips is True
    assert load_settings(env={"LOG_MASK_IPS": "off"}).log_mask_ips is False
    s = load_settings(env={"LOG_MASK_IPS": "maybe"})
    assert s.log_mask_ips is False and s.warnings[0].name == "LOG_MASK_IPS"

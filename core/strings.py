"""Centralised user-facing strings (French by default, English selectable).

Rules:
* Every message shown to the user lives here, keyed by a stable identifier.
* Both languages must define exactly the same keys and placeholders
  (enforced by ``tests/test_strings.py``).
* Strings are plain text: styling is applied by the caller, never via markup.
* This module has no third-party imports so it can be used by the bootstrap
  guard in ``main.py`` even when dependencies are missing.
"""

from __future__ import annotations

DEFAULT_LANG = "fr"

# Shown by main.py when a third-party dependency is not installed yet.
BOOTSTRAP_MISSING_DEPENDENCY = (
    "Dépendance manquante / Missing dependency: {name}\n"
    "→ pip install -r requirements.txt"
)

_FR: dict[str, str] = {
    # --- command line -------------------------------------------------------
    "arg_description": "Assistant IA pour l'administration Windows et Cisco.",
    "arg_debug_help": "Active les logs détaillés et affiche les erreurs Python complètes.",
    # --- banner & status line ----------------------------------------------
    "app_subtitle": "Assistant IA pour l'administration Windows et Cisco",
    "status_model": "Modèle",
    "status_api_key": "Clé API",
    "status_os": "Système",
    "status_admin": "Admin",
    "value_yes": "oui",
    "value_no": "non",
    "key_ok": "OK",
    "key_missing": "manquante",
    "api_key_hint": (
        "Aucune clé API valide : les fonctions IA sont désactivées. "
        "Copiez .env.example en .env et renseignez GEMINI_API_KEY (voir le README)."
    ),
    "config_invalid_value": "Valeur invalide pour {name} (« {value} ») : valeur par défaut utilisée ({default}).",
    # --- main menu ----------------------------------------------------------
    "menu_prompt": "Que souhaitez-vous faire ?",
    "menu_hint": "(↑/↓ pour naviguer, Entrée pour valider)",
    "menu_config": "Générateur de configuration Cisco (GNS3)",
    "menu_logs": "Analyser des logs",
    "menu_health": "Diagnostic de santé du système",
    "menu_settings": "Paramètres / Aide",
    "menu_exit": "Quitter",
    "module_not_ready": "Le module « {name} » n'est pas encore disponible dans cette version.",
    "press_enter": "Appuyez sur Entrée pour revenir au menu…",
    "goodbye": "À bientôt !",
    "interrupted": "Interruption détectée (Ctrl+C) : fermeture propre de l'application.",
    # --- errors -------------------------------------------------------------
    "unexpected_error": "Une erreur inattendue est survenue. Détails dans : {log_file} (ou relancez avec --debug).",
    "missing_dependency": "Dépendance manquante : « {name} ». Lancez : pip install -r requirements.txt",
    "non_interactive": (
        "Ce programme nécessite un terminal interactif (PowerShell, Windows Terminal, cmd…). "
        "Lancez-le directement depuis un terminal."
    ),
    # --- settings & help screen --------------------------------------------
    "settings_title": "Paramètres actifs",
    "settings_col_name": "Paramètre",
    "settings_col_value": "Valeur",
    "setting_api_key": "Clé API Gemini",
    "setting_model": "Modèle",
    "setting_lang": "Langue de l'interface",
    "setting_ai_timeout": "Délai d'attente IA (s)",
    "setting_ai_temperature": "Température IA",
    "setting_cpu": "Seuil CPU (%)",
    "setting_ram": "Seuil RAM (%)",
    "setting_disk": "Seuil disque (%)",
    "setting_services": "Services critiques",
    "setting_ps_timeout": "Délai PowerShell (s)",
    "setting_outputs": "Dossier de sortie",
    "setting_log_file": "Fichier de log",
    "setting_env_file": "Fichier .env",
    "env_found": "trouvé",
    "env_missing": "introuvable (copiez .env.example en .env)",
    "help_title": "Aide",
    "help_body": (
        "• Naviguez avec ↑/↓ et Entrée. Ctrl+C ferme l'application proprement.\n"
        "• Module 1 : décrivez votre besoin en darija, français ou anglais ; vous obtenez "
        "des commandes Cisco IOS à copier ou enregistrer.\n"
        "• Module 2 : analysez un fichier de logs (Cisco, Apache/Nginx, événements Windows). "
        "Les secrets sont masqués et votre accord est demandé avant tout envoi.\n"
        "• Module 3 : diagnostic local de Windows (scripts PowerShell en lecture seule) ; "
        "disponible uniquement sous Windows.\n"
        "• Sécurité : l'outil n'exécute JAMAIS une commande générée par l'IA. Il l'affiche, "
        "la copie ou l'enregistre : c'est à vous de la relire et de l'appliquer.\n"
        "• Configuration : modifiez le fichier .env (voir .env.example), puis relancez l'outil."
    ),
}

_EN: dict[str, str] = {
    # --- command line -------------------------------------------------------
    "arg_description": "AI assistant for Windows and Cisco administration.",
    "arg_debug_help": "Enable detailed logs and show full Python errors.",
    # --- banner & status line ----------------------------------------------
    "app_subtitle": "AI assistant for Windows & Cisco administration",
    "status_model": "Model",
    "status_api_key": "API key",
    "status_os": "System",
    "status_admin": "Admin",
    "value_yes": "yes",
    "value_no": "no",
    "key_ok": "OK",
    "key_missing": "missing",
    "api_key_hint": (
        "No valid API key: AI features are disabled. "
        "Copy .env.example to .env and set GEMINI_API_KEY (see the README)."
    ),
    "config_invalid_value": "Invalid value for {name} (\"{value}\"): default used ({default}).",
    # --- main menu ----------------------------------------------------------
    "menu_prompt": "What would you like to do?",
    "menu_hint": "(↑/↓ to navigate, Enter to select)",
    "menu_config": "Cisco Config Generator (GNS3)",
    "menu_logs": "Analyze Logs",
    "menu_health": "System Health Check",
    "menu_settings": "Settings / Help",
    "menu_exit": "Exit",
    "module_not_ready": "The \"{name}\" module is not available in this version yet.",
    "press_enter": "Press Enter to return to the menu…",
    "goodbye": "See you soon!",
    "interrupted": "Interrupted (Ctrl+C): closing the application cleanly.",
    # --- errors -------------------------------------------------------------
    "unexpected_error": "An unexpected error occurred. Details in: {log_file} (or rerun with --debug).",
    "missing_dependency": "Missing dependency: \"{name}\". Run: pip install -r requirements.txt",
    "non_interactive": (
        "This program needs an interactive terminal (PowerShell, Windows Terminal, cmd...). "
        "Run it directly from a terminal."
    ),
    # --- settings & help screen --------------------------------------------
    "settings_title": "Active settings",
    "settings_col_name": "Setting",
    "settings_col_value": "Value",
    "setting_api_key": "Gemini API key",
    "setting_model": "Model",
    "setting_lang": "Interface language",
    "setting_ai_timeout": "AI request timeout (s)",
    "setting_ai_temperature": "AI temperature",
    "setting_cpu": "CPU threshold (%)",
    "setting_ram": "RAM threshold (%)",
    "setting_disk": "Disk threshold (%)",
    "setting_services": "Critical services",
    "setting_ps_timeout": "PowerShell timeout (s)",
    "setting_outputs": "Output folder",
    "setting_log_file": "Log file",
    "setting_env_file": ".env file",
    "env_found": "found",
    "env_missing": "not found (copy .env.example to .env)",
    "help_title": "Help",
    "help_body": (
        "• Navigate with ↑/↓ and Enter. Ctrl+C closes the application cleanly.\n"
        "• Module 1: describe what you need in Darija, French or English; you get "
        "Cisco IOS commands to copy or save.\n"
        "• Module 2: analyze a log file (Cisco, Apache/Nginx, Windows events). "
        "Secrets are redacted and your confirmation is required before anything is sent.\n"
        "• Module 3: local Windows diagnostics (read-only PowerShell scripts); "
        "available on Windows only.\n"
        "• Safety: the tool NEVER executes an AI-generated command. It displays, copies or "
        "saves it: reviewing and applying it is up to you.\n"
        "• Configuration: edit the .env file (see .env.example), then restart the tool."
    ),
}

STRINGS: dict[str, dict[str, str]] = {"fr": _FR, "en": _EN}


def available_languages() -> tuple[str, ...]:
    """Return the language codes that have a complete string table."""
    return tuple(STRINGS)


def _active_language() -> str:
    """Return the UI language configured in ``.env`` (imported lazily)."""
    from core.settings import get_settings

    lang = get_settings().ui_lang
    return lang if lang in STRINGS else DEFAULT_LANG


def t(key: str, **kwargs: object) -> str:
    """Return the string ``key`` in the active language.

    Falls back to English, then to the key itself, so a missing translation
    never crashes the UI. ``kwargs`` are applied with ``str.format``.
    """
    template = STRINGS.get(_active_language(), {}).get(key) or STRINGS["en"].get(key) or key
    if not kwargs:
        return template
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError, ValueError):
        return template

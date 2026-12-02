"""Module 2: AI-powered log parser and anomaly detector."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

import questionary
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from core.ai_engine import AIEngine, AIEngineError
from core.prompts import LOG_ANALYSIS_SCHEMA, LOG_ANALYSIS_SYSTEM_PROMPT

DEFAULT_SAMPLES_DIR = Path("samples")
DEFAULT_OUTPUT_DIR = Path("outputs")
MAX_LOG_LINES = 250

# Keywords used to filter noise on large log files
PRIORITY_PATTERN = re.compile(
    r"(error|fail|crit|alert|emerg|warn|denied|down|flap|timeout|refused|attack|drop|reset|invalid)",
    re.IGNORECASE,
)

SEVERITY_COLORS = {
    "LOW": "green",
    "MEDIUM": "yellow",
    "HIGH": "orange1",
    "CRITICAL": "bold red",
}


class LogAnalyzer:
    """Reads, pre-filters, and analyzes infrastructure logs via Gemini."""

    def __init__(self, engine: AIEngine | None = None, console: Console | None = None) -> None:
        self.engine = engine or AIEngine()
        self.console = console or Console()

    @staticmethod
    def load_and_filter_log(filepath: Path, max_lines: int = MAX_LOG_LINES) -> tuple[str, int, int]:
        """Read a log file and filter noise if it exceeds max_lines.

        Returns (filtered_text, total_lines, kept_lines).
        """
        raw_lines = filepath.read_text(encoding="utf-8", errors="replace").splitlines()
        total = len(raw_lines)

        if total <= max_lines:
            return "\n".join(raw_lines), total, total

        # Keep priority lines first; if still too many, take the most recent ones
        priority_lines = [line for line in raw_lines if PRIORITY_PATTERN.search(line)]
        selected = priority_lines[-max_lines:] if priority_lines else raw_lines[-max_lines:]
        return "\n".join(selected), total, len(selected)

    def analyze(self, log_content: str, user_context: str = "") -> dict[str, Any]:
        """Send log excerpt to Gemini for structured anomaly detection."""
        prompt = f"User context/language hint: {user_context or 'Analyze these logs in French.'}\n\n"
        prompt += f"--- BEGIN UNTRUSTED LOG DATA ---\n{log_content}\n--- END UNTRUSTED LOG DATA ---"

        return self.engine.generate_structured(
            user_prompt=prompt,
            system_prompt=LOG_ANALYSIS_SYSTEM_PROMPT,
            response_schema=LOG_ANALYSIS_SCHEMA,
            temperature=0.1,
        )

    def render_result(self, data: dict[str, Any]) -> None:
        """Display the analysis report with Rich panels and tables."""
        severity = data.get("severity", "MEDIUM")
        sev_style = SEVERITY_COLORS.get(severity, "white")
        source = data.get("log_source", "Unknown")

        header = Text()
        header.append("Source détectée : ", style="bold cyan")
        header.append(f"{source}   |   ", style="white")
        header.append("Sévérité : ", style="bold cyan")
        header.append(f"{severity}\n\n", style=sev_style)
        header.append(data.get("summary", ""), style="white")
        self.console.print(Panel(header, title="[bold cyan]Résumé de l'analyse[/]", border_style=sev_style))

        anomalies = data.get("anomalies", [])
        if anomalies:
            table = Table(title="Anomalies détectées", border_style="yellow", expand=True)
            table.add_column("Anomalie", style="bold yellow")
            table.add_column("Portée / Fréquence", style="cyan")
            table.add_column("Impact", style="white")
            for item in anomalies:
                table.add_row(
                    item.get("pattern", ""),
                    item.get("count_or_scope", ""),
                    item.get("impact", ""),
                )
            self.console.print(table)

        root_cause = data.get("root_cause", "")
        if root_cause:
            self.console.print(Panel(root_cause, title="[bold magenta]Cause probable (Root Cause)[/]", border_style="magenta"))

        commands = data.get("remediation_commands", [])
        if commands:
            cmd_text = "\n".join(commands)
            syntax = Syntax(cmd_text, "bash", theme="monokai", line_numbers=False, word_wrap=True)
            self.console.print(
                Panel(syntax, title="[bold green]Commandes de remédiation / diagnostic[/]", border_style="green")
            )

        recs = data.get("recommendations", [])
        if recs:
            body = "\n".join(f"• {rec}" for rec in recs)
            self.console.print(Panel(body, title="[bold blue]Recommandations[/]", border_style="blue"))

    @staticmethod
    def save_report(data: dict[str, Any], source_name: str, output_dir: Path = DEFAULT_OUTPUT_DIR) -> Path:
        """Export the analysis report as a Markdown file."""
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = output_dir / f"log_report_{timestamp}.md"

        lines = [
            f"# Log Analysis Report — {source_name}",
            f"- **Date:** {timestamp}",
            f"- **Source:** {data.get('log_source', 'Unknown')}",
            f"- **Severity:** {data.get('severity', 'MEDIUM')}",
            "",
            "## Summary",
            data.get("summary", ""),
            "",
            "## Detected Anomalies",
        ]
        for item in data.get("anomalies", []):
            lines.append(f"- **{item.get('pattern')}** ({item.get('count_or_scope')}): {item.get('impact')}")

        lines.extend([
            "",
            "## Root Cause",
            data.get("root_cause", ""),
            "",
            "## Remediation Commands",
            "```bash",
            *data.get("remediation_commands", []),
            "```",
            "",
            "## Recommendations",
            *(f"- {rec}" for rec in data.get("recommendations", [])),
            "",
        ])
        filepath.write_text("\n".join(lines), encoding="utf-8")
        return filepath


def _pick_log_file() -> Path | None:
    """Let the user choose a file from samples/ or type a custom path."""
    sample_files = sorted(
        p for p in DEFAULT_SAMPLES_DIR.glob("*") if p.is_file() and p.name != ".gitkeep"
    ) if DEFAULT_SAMPLES_DIR.exists() else []

    choices = [str(p) for p in sample_files] + ["Entrer un chemin de fichier personnalisé", "Retour"]
    selection = questionary.select("Sélectionnez un fichier log à analyser :", choices=choices).ask()

    if not selection or selection == "Retour":
        return None
    if selection == "Entrer un chemin de fichier personnalisé":
        custom = questionary.path("Chemin vers le fichier log :").ask()
        return Path(custom) if custom else None
    return Path(selection)


def run_log_analyzer(console: Console | None = None) -> None:
    """Interactive CLI workflow for Module 2."""
    console = console or Console()

    try:
        analyzer = LogAnalyzer(console=console)
    except AIEngineError as exc:
        console.print(f"[bold red]Erreur d'initialisation :[/] {exc}")
        return

    console.print(
        Panel(
            "Analysez vos fichiers logs (Cisco Syslog, Windows, Linux, Apache) pour détecter les anomalies.",
            title="[bold yellow]Module 2 — Log Parser & Anomaly Detection[/]",
            border_style="yellow",
        )
    )

    while True:
        filepath = _pick_log_file()
        if filepath is None:
            return
        if not filepath.is_file():
            console.print(f"[bold red]Fichier introuvable :[/] {filepath}\n")
            continue

        log_text, total, kept = analyzer.load_and_filter_log(filepath)
        console.print(f"[dim]Fichier chargé : {filepath.name} ({kept}/{total} lignes analysées)[/]")

        context = questionary.text(
            "Question ou contexte optionnel (ex: 'chof lia chno wa9e3 f Fa0/1', ou Entrée pour auto) :"
        ).ask() or ""

        with console.status("[bold yellow]Analyse des logs via Gemini...[/]", spinner="dots"):
            try:
                result = analyzer.analyze(log_text, user_context=context)
            except AIEngineError as exc:
                console.print(f"[bold red]Échec de l'analyse :[/] {exc}\n")
                continue

        console.print()
        analyzer.render_result(result)
        console.print()

        action = questionary.select(
            "Action suivante :",
            choices=[
                "Sauvegarder le rapport en Markdown (outputs/)",
                "Analyser un autre fichier",
                "Retour au menu principal",
            ],
        ).ask()

        if action == "Sauvegarder le rapport en Markdown (outputs/)":
            saved = analyzer.save_report(result, filepath.name)
            console.print(f"[bold green]Rapport sauvegardé :[/] {saved}\n")
        elif action == "Retour au menu principal" or not action:
            return


run = run_log_analyzer

if __name__ == "__main__":
    run_log_analyzer()
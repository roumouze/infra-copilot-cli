"""Module 3: PowerShell bridge for local Windows system diagnostics."""

from __future__ import annotations

import json
import platform
import subprocess
from pathlib import Path
from typing import Any

import questionary
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from core.ai_engine import AIEngine, AIEngineError
from core.prompts import SYSTEM_HEALTH_SCHEMA, SYSTEM_HEALTH_SYSTEM_PROMPT

PS_SCRIPT_PATH = Path(__file__).parent / "ps_scripts" / "health_check.ps1"

STATUS_COLORS = {
    "HEALTHY": "bold green",
    "WARNING": "bold yellow",
    "CRITICAL": "bold red",
}


class PowerShellBridgeError(Exception):
    """Raised when PowerShell execution or JSON parsing fails."""


class SystemDiagnostics:
    """Executes local PowerShell health scripts and optionally runs AI analysis."""

    def __init__(self, console: Console | None = None) -> None:
        self.console = console or Console()

    @staticmethod
    def collect_health_data(script_path: Path = PS_SCRIPT_PATH) -> dict[str, Any]:
        """Run health_check.ps1 and return parsed system metrics."""
        if platform.system() != "Windows":
            raise PowerShellBridgeError("Ce module nécessite Windows (PowerShell).")
        if not script_path.is_file():
            raise PowerShellBridgeError(f"Script PowerShell introuvable : {script_path}")

        cmd = [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script_path),
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                encoding="utf-8",
                errors="replace",
            )
        except subprocess.TimeoutExpired as exc:
            raise PowerShellBridgeError("Délai dépassé lors de l'exécution de PowerShell (30s).") from exc
        except FileNotFoundError as exc:
            raise PowerShellBridgeError("Exécutable 'powershell' introuvable dans le PATH.") from exc

        if proc.returncode != 0:
            raise PowerShellBridgeError(f"Erreur PowerShell : {proc.stderr.strip()}")

        output = proc.stdout.strip()
        if not output:
            raise PowerShellBridgeError("Aucune donnée retournée par le script PowerShell.")

        try:
            return json.loads(output)
        except json.JSONDecodeError as exc:
            raise PowerShellBridgeError(f"Sortie JSON invalide depuis PowerShell : {exc}") from exc

    @staticmethod
    def _metric_color(percent: float) -> str:
        if percent >= 90:
            return "bold red"
        if percent >= 75:
            return "bold yellow"
        return "bold green"

    def render_dashboard(self, data: dict[str, Any]) -> None:
        """Display system health metrics in Rich panels and tables."""
        # 1. Overview Panel
        cpu = data.get("cpu_percent", 0)
        ram_pct = data.get("ram_percent", 0)
        ram_used = data.get("ram_used_gb", 0)
        ram_total = data.get("ram_total_gb", 0)

        overview = Text()
        overview.append("Hôte : ", style="bold cyan")
        overview.append(f"{data.get('hostname', 'N/A')}  |  ", style="bold white")
        overview.append("OS : ", style="bold cyan")
        overview.append(f"{data.get('os_name', 'N/A')}  |  ", style="white")
        overview.append("Uptime : ", style="bold cyan")
        overview.append(f"{data.get('uptime_hours', 0)} h\n", style="white")
        overview.append("CPU : ", style="bold cyan")
        overview.append(f"{cpu}%   ", style=self._metric_color(cpu))
        overview.append("RAM : ", style="bold cyan")
        overview.append(f"{ram_used} / {ram_total} Go ({ram_pct}%)", style=self._metric_color(ram_pct))

        self.console.print(Panel(overview, title="[bold green]État du système local (Windows)[/]", border_style="green"))

        # 2. Disks Table
        disks = data.get("disks", [])
        if disks:
            disk_table = Table(title="Disques locaux", border_style="cyan", expand=True)
            disk_table.add_column("Lecteur", style="bold cyan")
            disk_table.add_column("Capacité (Go)", justify="right")
            disk_table.add_column("Libre (Go)", justify="right")
            disk_table.add_column("Utilisation", justify="right")
            for d in disks:
                pct = d.get("used_percent", 0)
                disk_table.add_row(
                    str(d.get("drive", "")),
                    f"{d.get('size_gb', 0):.1f}",
                    f"{d.get('free_gb', 0):.1f}",
                    f"[{self._metric_color(pct)}]{pct}%[/]",
                )
            self.console.print(disk_table)

        # 3. Stopped Automatic Services
        stopped = data.get("stopped_services", [])
        if stopped:
            svc_table = Table(title="Services automatiques arrêtés (Top 10)", border_style="yellow", expand=True)
            svc_table.add_column("Nom", style="bold yellow")
            svc_table.add_column("Description", style="white")
            svc_table.add_column("État", style="red")
            for s in stopped:
                svc_table.add_row(s.get("name", ""), s.get("display_name", ""), s.get("state", ""))
            self.console.print(svc_table)

        # 4. Recent System Event Log Errors
        errors = data.get("recent_errors", [])
        if errors:
            err_table = Table(title="Dernières erreurs (Journal Système)", border_style="red", expand=True)
            err_table.add_column("Date", style="dim", width=19)
            err_table.add_column("ID", style="bold red", width=6)
            err_table.add_column("Source", style="cyan", width=22)
            err_table.add_column("Message", style="white")
            for e in errors:
                err_table.add_row(
                    str(e.get("time", "")),
                    str(e.get("id", "")),
                    str(e.get("provider", "")),
                    str(e.get("message", "")),
                )
            self.console.print(err_table)
        else:
            self.console.print("[green]Aucune erreur critique récente dans le journal Système.[/]")

    def render_ai_diagnosis(self, ai_data: dict[str, Any]) -> None:
        """Render Gemini's system health assessment."""
        status = ai_data.get("status", "WARNING")
        style = STATUS_COLORS.get(status, "white")

        header = Text()
        header.append("Verdict IA : ", style="bold cyan")
        header.append(f"{status}\n\n", style=style)
        header.append(ai_data.get("summary", ""), style="white")
        self.console.print(Panel(header, title="[bold magenta]Diagnostic IA (Gemini)[/]", border_style=style))

        issues = ai_data.get("issues", [])
        if issues:
            body = "\n".join(f"• {i}" for i in issues)
            self.console.print(Panel(body, title="[bold yellow]Problèmes détectés[/]", border_style="yellow"))

        cmds = ai_data.get("powershell_commands", [])
        if cmds:
            syntax = Syntax("\n".join(cmds), "powershell", theme="monokai", word_wrap=True)
            self.console.print(Panel(syntax, title="[bold green]Commandes PowerShell suggérées[/]", border_style="green"))

        recs = ai_data.get("recommendations", [])
        if recs:
            body = "\n".join(f"• {r}" for r in recs)
            self.console.print(Panel(body, title="[bold blue]Recommandations[/]", border_style="blue"))


def run_system_diagnostics(console: Console | None = None) -> None:
    """Interactive CLI workflow for Module 3."""
    console = console or Console()
    diag = SystemDiagnostics(console=console)

    console.print(
        Panel(
            "Collecte locale des métriques Windows (CPU, RAM, Disques, Services, Event Logs) via PowerShell.",
            title="[bold green]Module 3 — Local System Diagnostics[/]",
            border_style="green",
        )
    )

    with console.status("[bold green]Collecte des données système via PowerShell...[/]", spinner="dots"):
        try:
            health_data = diag.collect_health_data()
        except PowerShellBridgeError as exc:
            console.print(f"[bold red]Erreur de collecte :[/] {exc}")
            return

    console.print()
    diag.render_dashboard(health_data)
    console.print()

    action = questionary.select(
        "Action suivante :",
        choices=[
            "Analyser cet état système avec Gemini (Diagnostic IA)",
            "Actualiser les métriques",
            "Retour au menu principal",
        ],
    ).ask()

    if action == "Analyser cet état système avec Gemini (Diagnostic IA)":
        try:
            engine = AIEngine()
            prompt = (
                "Analyze this Windows system health snapshot in French:\n\n"
                f"--- BEGIN UNTRUSTED SYSTEM SNAPSHOT ---\n{json.dumps(health_data, ensure_ascii=False)}\n"
                "--- END UNTRUSTED SYSTEM SNAPSHOT ---"
            )
            with console.status("[bold magenta]Analyse IA en cours via Gemini...[/]", spinner="dots"):
                ai_result = engine.generate_structured(
                    user_prompt=prompt,
                    system_prompt=SYSTEM_HEALTH_SYSTEM_PROMPT,
                    response_schema=SYSTEM_HEALTH_SCHEMA,
                    temperature=0.1,
                )
            console.print()
            diag.render_ai_diagnosis(ai_result)
        except AIEngineError as exc:
            console.print(f"[bold red]Échec de l'analyse IA :[/] {exc}")
    elif action == "Actualiser les métriques":
        run_system_diagnostics(console=console)


run = run_system_diagnostics

if __name__ == "__main__":
    run_system_diagnostics()
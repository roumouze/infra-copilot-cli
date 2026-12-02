"""Module 1: AI-powered Cisco IOS configuration generator for GNS3 / Packet Tracer."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import questionary
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.text import Text

from core.ai_engine import AIEngine, AIEngineError
from core.prompts import CISCO_CONFIG_SCHEMA, CISCO_CONFIG_SYSTEM_PROMPT

try:
    import pyperclip
except ImportError:
    pyperclip = None  # Dégradation propre si pyperclip est absent

DEFAULT_OUTPUT_DIR = Path("outputs")


class CiscoConfigGenerator:
    """Orchestrates Cisco IOS config generation, rendering, clipboard copy, and export."""

    def __init__(self, engine: AIEngine | None = None, console: Console | None = None) -> None:
        self.engine = engine or AIEngine()
        self.console = console or Console()

    def generate(self, user_request: str) -> dict[str, Any]:
        """Generate structured Cisco IOS configuration from a natural language prompt."""
        return self.engine.generate_structured(
            user_prompt=user_request,
            system_prompt=CISCO_CONFIG_SYSTEM_PROMPT,
            response_schema=CISCO_CONFIG_SCHEMA,
            temperature=0.2,
        )

    def render_result(self, data: dict[str, Any]) -> None:
        """Display the generated configuration and metadata in Rich panels."""
        device = data.get("device_type", "Cisco IOS")
        summary = data.get("summary", "")

        header = Text()
        header.append(f"Équipement cible : ", style="bold cyan")
        header.append(f"{device}\n", style="bold white")
        header.append(summary, style="white")
        self.console.print(Panel(header, title="[bold green]Résumé de la configuration[/]", border_style="green"))

        commands_text = "\n".join(data.get("commands", []))
        if commands_text:
            syntax = Syntax(commands_text, "bash", theme="monokai", line_numbers=False, word_wrap=True)
            self.console.print(
                Panel(syntax, title="[bold cyan]Commandes Cisco IOS (Prêt pour GNS3)[/]", border_style="cyan")
            )

        verif_text = "\n".join(data.get("verification_commands", []))
        if verif_text:
            verif_syntax = Syntax(verif_text, "bash", theme="monokai", line_numbers=False, word_wrap=True)
            self.console.print(
                Panel(verif_syntax, title="[bold blue]Commandes de vérification[/]", border_style="blue")
            )

        assumptions = data.get("assumptions", [])
        if assumptions:
            body = "\n".join(f"• {item}" for item in assumptions)
            self.console.print(Panel(body, title="[bold yellow]Hypothèses retenues[/]", border_style="yellow"))

        warnings = data.get("warnings", [])
        if warnings:
            body = "\n".join(f"⚠ {item}" for item in warnings)
            self.console.print(Panel(body, title="[bold red]Avertissements[/]", border_style="red"))

    @staticmethod
    def copy_commands(commands: list[str]) -> tuple[bool, str]:
        """Copy Cisco commands to the system clipboard."""
        if pyperclip is None:
            return False, "pyperclip n'est pas installé (pip install pyperclip)."
        try:
            pyperclip.copy("\n".join(commands))
            return True, "Commandes copiées dans le presse-papiers (Ctrl+V dans GNS3)."
        except Exception as exc:
            return False, f"Impossible d'accéder au presse-papiers : {exc}"

    @staticmethod
    def save_to_file(data: dict[str, Any], output_dir: Path = DEFAULT_OUTPUT_DIR) -> Path:
        """Export commands to a timestamped .txt file with Cisco IOS comments (!)."""
        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        device_slug = (
            data.get("device_type", "cisco")
            .lower()
            .replace(" ", "_")
            .replace("/", "-")
        )
        filepath = output_dir / f"{device_slug}_{timestamp}.txt"

        lines = [
            f"! Smart IT Infrastructure Assistant - Generated {timestamp}",
            f"! Device: {data.get('device_type', 'Cisco IOS')}",
            f"! Summary: {data.get('summary', '')}",
            "!",
            *data.get("commands", []),
            "!",
            "! --- Verification Commands ---",
            *(f"! {cmd}" for cmd in data.get("verification_commands", [])),
            "",
        ]
        filepath.write_text("\n".join(lines), encoding="utf-8")
        return filepath


def run_config_generator(console: Console | None = None) -> None:
    """Interactive CLI workflow for Module 1."""
    console = console or Console()

    try:
        generator = CiscoConfigGenerator(console=console)
    except AIEngineError as exc:
        console.print(f"[bold red]Erreur d'initialisation :[/] {exc}")
        return

    console.print(
        Panel(
            "Décrivez la configuration Cisco souhaitée (Darija, Français ou Anglais).\n"
            "[dim]Exemple : Créer VLAN 10 smito HR, VLAN 20 IT, w dir Trunk f Fa0/1[/]",
            title="[bold cyan]Module 1 — AI Network Configurator[/]",
            border_style="cyan",
        )
    )

    while True:
        user_request = questionary.text("Votre demande réseau (laisser vide pour quitter) :").ask()
        if not user_request or not user_request.strip():
            break

        with console.status("[bold cyan]Génération des commandes Cisco IOS via Gemini...[/]", spinner="dots"):
            try:
                result = generator.generate(user_request.strip())
            except AIEngineError as exc:
                console.print(f"[bold red]Échec de la génération :[/] {exc}\n")
                continue

        console.print()
        generator.render_result(result)
        console.print()

        # Post-generation actions
        while True:
            action = questionary.select(
                "Que souhaitez-vous faire ?",
                choices=[
                    "Copier les commandes (Presse-papiers)",
                    "Sauvegarder en .txt (dossier outputs/)",
                    "Nouvelle configuration",
                    "Retour au menu principal",
                ],
            ).ask()

            if action == "Copier les commandes (Presse-papiers)":
                ok, msg = generator.copy_commands(result.get("commands", []))
                style = "bold green" if ok else "bold yellow"
                console.print(f"[{style}]{msg}[/]\n")
            elif action == "Sauvegarder en .txt (dossier outputs/)":
                saved_path = generator.save_to_file(result)
                console.print(f"[bold green]Fichier sauvegardé :[/] {saved_path}\n")
            elif action == "Nouvelle configuration":
                break
            else:
                return


run = run_config_generator

if __name__ == "__main__":
    run_config_generator()
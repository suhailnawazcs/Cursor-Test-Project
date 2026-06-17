"""Rich terminal output for discovery reports."""

from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from os_discovery.models import DiscoveryReport, Project


console = Console()


def print_report(report: DiscoveryReport, verbose: bool = False) -> None:
    console.print()
    console.print(
        Panel(
            report.summary,
            title="[bold cyan]Open Source Discovery Agent[/bold cyan]",
            border_style="cyan",
        )
    )
    console.print()

    table = Table(title="Discovered Projects", show_lines=True)
    table.add_column("#", style="dim", width=3)
    table.add_column("Project", style="bold")
    table.add_column("Source", style="magenta")
    table.add_column("Score", justify="right", style="green")
    table.add_column("Stars", justify="right")
    table.add_column("Language")
    table.add_column("License")
    table.add_column("Activity")

    for i, project in enumerate(report.projects, 1):
        activity_style = {
            "active": "green",
            "moderate": "yellow",
            "stale": "red",
            "unknown": "dim",
        }.get(project.activity_label, "dim")

        table.add_row(
            str(i),
            project.full_name,
            project.source.value,
            f"{project.score:.1f}",
            f"{project.stars:,}" if project.stars else "—",
            project.language or "—",
            project.license_spdx or "—",
            Text(project.activity_label, style=activity_style),
        )

    console.print(table)

    if verbose:
        console.print()
        for i, project in enumerate(report.projects, 1):
            _print_project_detail(i, project)


def _print_project_detail(index: int, project: Project) -> None:
    lines = [
        f"[bold]{index}. {project.full_name}[/bold]",
        f"URL: {project.url}",
    ]
    if project.description:
        lines.append(f"Description: {project.description}")
    if project.topics:
        lines.append(f"Topics: {', '.join(project.topics[:8])}")
    if project.score_breakdown:
        breakdown = " | ".join(
            f"{k}: {v}" for k, v in project.score_breakdown.items()
        )
        lines.append(f"Score breakdown: {breakdown}")
    console.print(Panel("\n".join(lines), border_style="blue"))


def export_json(report: DiscoveryReport, path: Path) -> None:
    data = report.model_dump(mode="json")
    path.write_text(json.dumps(data, indent=2, default=str))
    console.print(f"[green]Report exported to[/green] {path}")

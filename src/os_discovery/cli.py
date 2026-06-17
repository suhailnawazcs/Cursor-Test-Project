"""Command-line interface for the Open Source Discovery Agent."""

from __future__ import annotations

import asyncio
from pathlib import Path

import click

from os_discovery.agent import DiscoveryAgent
from os_discovery.config import get_config
from os_discovery.display import export_json, print_report
from os_discovery.models import DiscoveryQuery, SourceType


@click.group()
@click.version_option(package_name="opensource-discovery-agent")
def main() -> None:
    """Discover and evaluate open source projects across GitHub and PyPI."""


@main.command("search")
@click.argument("query")
@click.option("--source", "-s", "sources", multiple=True, type=click.Choice(["github", "pypi"]))
@click.option("--language", "-l", help="Filter by programming language (GitHub)")
@click.option("--min-stars", type=int, default=0, help="Minimum GitHub stars")
@click.option("--license", "licenses", multiple=True, help="Allowed SPDX license IDs")
@click.option("--topic", "topics", multiple=True, help="Required GitHub topics")
@click.option("--max-results", "-n", type=int, default=20, help="Max results to return")
@click.option("--sort", "sort_by", type=click.Choice(["score", "stars", "updated"]), default="score")
@click.option("--verbose", "-v", is_flag=True, help="Show detailed project info")
@click.option("--json-out", type=click.Path(path_type=Path), help="Export report as JSON")
@click.option("--config", "config_path", type=click.Path(path_type=Path), help="Config file path")
def search_cmd(
    query: str,
    sources: tuple[str, ...],
    language: str | None,
    min_stars: int,
    licenses: tuple[str, ...],
    topics: tuple[str, ...],
    max_results: int,
    sort_by: str,
    verbose: bool,
    json_out: Path | None,
    config_path: Path | None,
) -> None:
    """Search for open source projects matching QUERY."""
    source_types = (
        [SourceType(s) for s in sources]
        if sources
        else [SourceType.GITHUB, SourceType.PYPI]
    )
    config = get_config(config_path)
    if max_results == 20:
        max_results = config.default_max_results

    discovery_query = DiscoveryQuery(
        query=query,
        sources=source_types,
        language=language,
        min_stars=min_stars,
        license_filter=list(licenses) if licenses else None,
        topics=list(topics),
        max_results=max_results,
        sort_by=sort_by,
    )

    agent = DiscoveryAgent(config)
    report = asyncio.run(agent.discover(discovery_query))
    print_report(report, verbose=verbose)

    if json_out:
        export_json(report, json_out)


@main.command("recommend")
@click.argument("query")
@click.option("--language", "-l", help="Preferred programming language")
@click.option("--config", "config_path", type=click.Path(path_type=Path))
def recommend_cmd(query: str, language: str | None, config_path: Path | None) -> None:
    """Get a single top recommendation for QUERY."""
    config = get_config(config_path)
    discovery_query = DiscoveryQuery(
        query=query,
        sources=[SourceType.GITHUB, SourceType.PYPI],
        language=language,
        min_stars=10,
        max_results=1,
        sort_by="score",
    )
    agent = DiscoveryAgent(config)
    report = asyncio.run(agent.discover(discovery_query))

    if report.top_project:
        p = report.top_project
        click.echo(f"Recommendation: {p.full_name}")
        click.echo(f"URL: {p.url}")
        click.echo(f"Score: {p.score}/100")
        if p.description:
            click.echo(f"Description: {p.description}")
    else:
        click.echo("No matching projects found.")


@main.command("compare")
@click.argument("projects", nargs=-1, required=True)
@click.option("--config", "config_path", type=click.Path(path_type=Path))
def compare_cmd(projects: tuple[str, ...], config_path: Path | None) -> None:
    """Compare multiple projects by searching for each."""
    config = get_config(config_path)
    agent = DiscoveryAgent(config)
    all_results = []

    for name in projects:
        q = DiscoveryQuery(query=name, sources=[SourceType.GITHUB], max_results=3)
        report = asyncio.run(agent.discover(q))
        if report.projects:
            all_results.append(report.projects[0])

    if not all_results:
        click.echo("No projects found to compare.")
        return

    from os_discovery.display import console
    from rich.table import Table

    table = Table(title="Project Comparison")
    table.add_column("Project", style="bold")
    table.add_column("Score", justify="right")
    table.add_column("Stars", justify="right")
    table.add_column("Activity")
    table.add_column("License")

    for p in sorted(all_results, key=lambda x: x.score, reverse=True):
        table.add_row(
            p.full_name,
            f"{p.score:.1f}",
            f"{p.stars:,}",
            p.activity_label,
            p.license_spdx or "—",
        )
    console.print(table)


if __name__ == "__main__":
    main()

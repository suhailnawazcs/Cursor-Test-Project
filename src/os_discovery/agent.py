"""Core discovery agent orchestrator."""

from __future__ import annotations

import asyncio
from pathlib import Path

from os_discovery.analysis.filters import apply_filters, deduplicate_projects
from os_discovery.analysis.scorer import rank_projects
from os_discovery.config import Config, get_config
from os_discovery.models import DiscoveryQuery, DiscoveryReport, Project, SourceType
from os_discovery.sources.github import GitHubSource
from os_discovery.sources.pypi import PyPISource
from os_discovery.utils.http import HttpClient


class DiscoveryAgent:
    """
    Intelligent agent that searches multiple open source registries,
    scores results, and produces actionable discovery reports.
    """

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or get_config()

    async def discover(self, query: DiscoveryQuery) -> DiscoveryReport:
        async with HttpClient(self.config) as http:
            sources_searched: list[SourceType] = []
            tasks = []
            source_map = {
                SourceType.GITHUB: GitHubSource(http, self.config),
                SourceType.PYPI: PyPISource(http, self.config),
            }
            for source_type in query.sources:
                if source_type in source_map:
                    sources_searched.append(source_type)
                    tasks.append(source_map[source_type].search(query))

            results = await asyncio.gather(*tasks, return_exceptions=True)
            all_projects: list[Project] = []
            for result in results:
                if isinstance(result, Exception):
                    continue
                all_projects.extend(result)

        total_found = len(all_projects)
        filtered = apply_filters(all_projects, query)
        deduped = deduplicate_projects(filtered)
        ranked = rank_projects(deduped, sort_by=query.sort_by)
        top = ranked[: query.max_results]
        summary = self._generate_summary(query, top, total_found)

        return DiscoveryReport(
            query=query,
            projects=top,
            total_found=total_found,
            sources_searched=sources_searched,
            summary=summary,
        )

    def discover_sync(self, query: DiscoveryQuery) -> DiscoveryReport:
        return asyncio.run(self.discover(query))

    def _generate_summary(
        self, query: DiscoveryQuery, projects: list[Project], total_found: int
    ) -> str:
        if not projects:
            return (
                f"No projects matched '{query.query}' across "
                f"{', '.join(s.value for s in query.sources)}."
            )

        top = projects[0]
        lines = [
            f"Found {total_found} projects for '{query.query}'; "
            f"showing top {len(projects)} after scoring.",
            f"Top recommendation: {top.full_name} (score {top.score}/100)",
        ]
        if top.description:
            lines.append(f"  {top.description[:120]}")
        if top.stars:
            lines.append(f"  Stars: {top.stars:,} | Language: {top.language or 'N/A'}")
        active = sum(1 for p in projects if p.activity_label == "active")
        lines.append(f"  {active}/{len(projects)} results are actively maintained.")
        return "\n".join(lines)

    @classmethod
    def from_config_file(cls, path: Path) -> DiscoveryAgent:
        return cls(get_config(path))

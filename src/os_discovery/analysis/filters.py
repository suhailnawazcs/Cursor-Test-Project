"""Filter discovered projects by query criteria."""

from __future__ import annotations

from os_discovery.models import DiscoveryQuery, Project


def apply_filters(projects: list[Project], query: DiscoveryQuery) -> list[Project]:
    filtered: list[Project] = []
    for project in projects:
        if query.min_stars and project.stars < query.min_stars:
            continue
        if query.language and project.language:
            if project.language.lower() != query.language.lower():
                continue
        if query.license_filter and project.license_spdx:
            allowed = {lic.lower() for lic in query.license_filter}
            if project.license_spdx.lower() not in allowed:
                continue
        if query.topics:
            project_topics = {t.lower() for t in project.topics}
            required = {t.lower() for t in query.topics}
            if not required.intersection(project_topics):
                continue
        filtered.append(project)
    return filtered


def deduplicate_projects(projects: list[Project]) -> list[Project]:
    """Merge duplicates found across sources by normalized name."""
    seen: dict[str, Project] = {}
    for project in projects:
        key = project.name.lower().replace("-", "").replace("_", "")
        existing = seen.get(key)
        if existing is None:
            seen[key] = project
            continue
        if project.stars > existing.stars or project.score > existing.score:
            seen[key] = project
    return list(seen.values())

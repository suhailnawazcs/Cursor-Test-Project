"""GitHub repository discovery source."""

from __future__ import annotations

from datetime import datetime

from os_discovery.config import Config
from os_discovery.models import (
    COPYLEFT_LICENSES,
    DiscoveryQuery,
    LicenseCategory,
    PERMISSIVE_LICENSES,
    Project,
    SourceType,
)
from os_discovery.sources.base import DiscoverySource
from os_discovery.utils.http import HttpClient


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _classify_license(spdx: str | None) -> LicenseCategory:
    if not spdx:
        return LicenseCategory.UNKNOWN
    key = spdx.lower().strip()
    if key in PERMISSIVE_LICENSES:
        return LicenseCategory.PERMISSIVE
    if key in COPYLEFT_LICENSES:
        return LicenseCategory.COPYLEFT
    if key in {"unlicense", "cc0-1.0"}:
        return LicenseCategory.PUBLIC_DOMAIN
    return LicenseCategory.UNKNOWN


class GitHubSource(DiscoverySource):
    source_type = SourceType.GITHUB

    def __init__(self, http: HttpClient, config: Config) -> None:
        super().__init__(http)
        self.config = config

    def _build_search_query(self, query: DiscoveryQuery) -> str:
        parts = [query.query]
        if query.language:
            parts.append(f"language:{query.language}")
        if query.min_stars:
            parts.append(f"stars:>={query.min_stars}")
        for topic in query.topics:
            parts.append(f"topic:{topic}")
        if query.license_filter:
            for lic in query.license_filter:
                parts.append(f"license:{lic}")
        return " ".join(parts)

    async def search(self, query: DiscoveryQuery) -> list[Project]:
        q = self._build_search_query(query)
        per_page = min(query.max_results, 100)
        url = f"{self.config.github_api_url}/search/repositories"
        params = {
            "q": q,
            "sort": "stars",
            "order": "desc",
            "per_page": per_page,
        }
        response = await self.http.get(
            url,
            headers=self.config.headers(),
            params=params,
        )
        response.raise_for_status()
        data = response.json()
        projects: list[Project] = []
        for item in data.get("items", []):
            license_info = item.get("license") or {}
            spdx = license_info.get("spdx_id")
            if spdx == "NOASSERTION":
                spdx = None
            projects.append(
                Project(
                    name=item["name"],
                    full_name=item["full_name"],
                    description=item.get("description"),
                    url=item["html_url"],
                    source=SourceType.GITHUB,
                    stars=item.get("stargazers_count", 0),
                    forks=item.get("forks_count", 0),
                    open_issues=item.get("open_issues_count", 0),
                    language=item.get("language"),
                    license_spdx=spdx,
                    license_category=_classify_license(spdx),
                    topics=item.get("topics", []),
                    last_updated=_parse_datetime(item.get("updated_at")),
                    created_at=_parse_datetime(item.get("created_at")),
                    metadata={
                        "default_branch": item.get("default_branch"),
                        "archived": item.get("archived", False),
                        "watchers": item.get("watchers_count", 0),
                    },
                )
            )
        return projects

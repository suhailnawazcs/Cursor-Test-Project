"""PyPI package discovery source."""

from __future__ import annotations

import re
from datetime import datetime

from os_discovery.config import Config
from os_discovery.models import DiscoveryQuery, Project, SourceType
from os_discovery.sources.base import DiscoverySource
from os_discovery.sources.github import _classify_license
from os_discovery.utils.http import HttpClient


class PyPISource(DiscoverySource):
    source_type = SourceType.PYPI

    def __init__(self, http: HttpClient, config: Config) -> None:
        super().__init__(http)
        self.config = config

    async def search(self, query: DiscoveryQuery) -> list[Project]:
        names = await self._search_pypi(query)
        projects: list[Project] = []
        for name in names[: query.max_results]:
            detail = await self._fetch_package_detail(name)
            if detail:
                projects.append(detail)
        return projects

    async def _search_pypi(self, query: DiscoveryQuery) -> list[str]:
        url = "https://pypi.org/search/"
        params = {"q": query.query}
        headers = {"User-Agent": self.config.user_agent}
        response = await self.http.get(url, headers=headers, params=params)
        response.raise_for_status()
        pattern = r'href="/project/([^/]+)/"'
        return list(dict.fromkeys(re.findall(pattern, response.text)))

    async def _fetch_package_detail(self, name: str) -> Project | None:
        url = f"https://pypi.org/pypi/{name}/json"
        headers = {"User-Agent": self.config.user_agent}
        try:
            response = await self.http.get(url, headers=headers)
            if response.status_code == 404:
                return None
            response.raise_for_status()
        except Exception:
            return None

        data = response.json()
        info = data.get("info", {})
        releases = data.get("releases", {})

        last_updated = None
        for version_files in releases.values():
            for f in version_files:
                upload_time = f.get("upload_time")
                if upload_time:
                    dt = datetime.fromisoformat(upload_time.replace("Z", "+00:00"))
                    if last_updated is None or dt > last_updated:
                        last_updated = dt

        spdx = None
        classifiers = info.get("classifiers") or []
        for c in classifiers:
            if c.startswith("License :: OSI Approved ::"):
                spdx = c.split("::")[-1].strip()
                break

        keywords = (info.get("keywords") or "").split(",")
        topics = [k.strip() for k in keywords if k.strip()]

        return Project(
            name=info.get("name", name),
            full_name=f"pypi/{info.get('name', name)}",
            description=info.get("summary"),
            url=info.get("project_url") or f"https://pypi.org/project/{name}/",
            source=SourceType.PYPI,
            stars=0,
            language="Python",
            license_spdx=spdx,
            license_category=_classify_license(spdx.lower() if spdx else None),
            topics=topics,
            last_updated=last_updated,
            metadata={
                "version": info.get("version"),
                "author": info.get("author"),
                "requires_python": info.get("requires_python"),
                "home_page": info.get("home_page"),
                "classifiers": classifiers,
            },
        )

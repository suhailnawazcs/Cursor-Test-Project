"""Data models for the discovery agent."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class SourceType(str, Enum):
    GITHUB = "github"
    PYPI = "pypi"


class LicenseCategory(str, Enum):
    PERMISSIVE = "permissive"
    COPYLEFT = "copyleft"
    PUBLIC_DOMAIN = "public_domain"
    PROPRIETARY = "proprietary"
    UNKNOWN = "unknown"


PERMISSIVE_LICENSES = {
    "mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "isc",
    "unlicense", "0bsd", "wtfpl", "zlib",
}
COPYLEFT_LICENSES = {
    "gpl-2.0", "gpl-3.0", "lgpl-2.1", "lgpl-3.0", "agpl-3.0", "mpl-2.0",
}


class Project(BaseModel):
    """A discovered open source project."""

    name: str
    full_name: str
    description: str | None = None
    url: HttpUrl | str
    source: SourceType
    stars: int = 0
    forks: int = 0
    open_issues: int = 0
    language: str | None = None
    license_spdx: str | None = None
    license_category: LicenseCategory = LicenseCategory.UNKNOWN
    topics: list[str] = Field(default_factory=list)
    last_updated: datetime | None = None
    created_at: datetime | None = None
    score: float = 0.0
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def activity_label(self) -> str:
        if not self.last_updated:
            return "unknown"
        days = (datetime.now(tz=self.last_updated.tzinfo) - self.last_updated).days
        if days <= 30:
            return "active"
        if days <= 180:
            return "moderate"
        return "stale"


class DiscoveryQuery(BaseModel):
    """Search criteria for the discovery agent."""

    query: str
    sources: list[SourceType] = Field(
        default_factory=lambda: [SourceType.GITHUB, SourceType.PYPI]
    )
    language: str | None = None
    min_stars: int = 0
    license_filter: list[str] | None = None
    topics: list[str] = Field(default_factory=list)
    max_results: int = 20
    sort_by: str = "score"


class DiscoveryReport(BaseModel):
    """Final report from a discovery run."""

    query: DiscoveryQuery
    projects: list[Project]
    total_found: int
    sources_searched: list[SourceType]
    generated_at: datetime = Field(default_factory=datetime.now)
    summary: str = ""

    @property
    def top_project(self) -> Project | None:
        return self.projects[0] if self.projects else None

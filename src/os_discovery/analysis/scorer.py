"""Score and rank discovered projects."""

from __future__ import annotations

import math
from datetime import datetime, timezone

from os_discovery.models import LicenseCategory, Project, SourceType


class ProjectScorer:
    """Multi-factor scoring engine for open source projects."""

    WEIGHTS = {
        "popularity": 0.30,
        "activity": 0.25,
        "community": 0.20,
        "license": 0.15,
        "metadata": 0.10,
    }

    def score(self, project: Project) -> Project:
        breakdown = {
            "popularity": self._popularity_score(project),
            "activity": self._activity_score(project),
            "community": self._community_score(project),
            "license": self._license_score(project),
            "metadata": self._metadata_score(project),
        }
        total = sum(breakdown[k] * self.WEIGHTS[k] for k in breakdown)
        project.score = round(total * 100, 2)
        project.score_breakdown = {k: round(v * 100, 2) for k, v in breakdown.items()}
        return project

    def _popularity_score(self, project: Project) -> float:
        if project.source == SourceType.PYPI:
            version = project.metadata.get("version")
            return 0.6 if version else 0.3
        stars = project.stars
        if stars <= 0:
            return 0.0
        return min(1.0, math.log10(stars + 1) / 5)

    def _activity_score(self, project: Project) -> float:
        if not project.last_updated:
            return 0.3
        now = datetime.now(tz=project.last_updated.tzinfo or timezone.utc)
        days = (now - project.last_updated).days
        if days <= 7:
            return 1.0
        if days <= 30:
            return 0.9
        if days <= 90:
            return 0.7
        if days <= 180:
            return 0.5
        if days <= 365:
            return 0.3
        return 0.1

    def _community_score(self, project: Project) -> float:
        if project.source == SourceType.PYPI:
            classifiers = project.metadata.get("classifiers") or []
            return min(1.0, len(classifiers) / 20)
        forks = project.forks
        issues = project.open_issues
        fork_score = min(1.0, math.log10(forks + 1) / 4) if forks else 0.0
        issue_score = 0.5 if 0 < issues < 100 else (0.3 if issues >= 100 else 0.1)
        return fork_score * 0.6 + issue_score * 0.4

    def _license_score(self, project: Project) -> float:
        mapping = {
            LicenseCategory.PERMISSIVE: 1.0,
            LicenseCategory.PUBLIC_DOMAIN: 1.0,
            LicenseCategory.COPYLEFT: 0.6,
            LicenseCategory.UNKNOWN: 0.4,
            LicenseCategory.PROPRIETARY: 0.0,
        }
        return mapping.get(project.license_category, 0.4)

    def _metadata_score(self, project: Project) -> float:
        score = 0.0
        if project.description:
            score += 0.3
        if project.topics:
            score += min(0.3, len(project.topics) * 0.05)
        if project.language:
            score += 0.2
        if project.metadata.get("archived"):
            score -= 0.5
        return max(0.0, min(1.0, score + 0.2))


def rank_projects(projects: list[Project], sort_by: str = "score") -> list[Project]:
    scorer = ProjectScorer()
    scored = [scorer.score(p) for p in projects]
    if sort_by == "stars":
        return sorted(scored, key=lambda p: p.stars, reverse=True)
    if sort_by == "updated":
        return sorted(
            scored,
            key=lambda p: p.last_updated or datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )
    return sorted(scored, key=lambda p: p.score, reverse=True)

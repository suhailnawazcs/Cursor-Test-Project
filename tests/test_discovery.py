"""Tests for the Open Source Discovery Agent."""

from datetime import datetime, timezone

from datetime import datetime, timezone

from os_discovery.analysis.filters import apply_filters, deduplicate_projects
from os_discovery.analysis.scorer import ProjectScorer, rank_projects
from os_discovery.models import (
    DiscoveryQuery,
    LicenseCategory,
    Project,
    SourceType,
)


def _make_project(**kwargs) -> Project:
    defaults = {
        "name": "test-project",
        "full_name": "user/test-project",
        "url": "https://github.com/user/test-project",
        "source": SourceType.GITHUB,
        "stars": 1000,
        "forks": 100,
        "language": "Python",
        "license_spdx": "MIT",
        "license_category": LicenseCategory.PERMISSIVE,
        "last_updated": datetime.now(timezone.utc),
    }
    defaults.update(kwargs)
    return Project(**defaults)


class TestProjectScorer:
    def test_high_star_project_scores_well(self):
        project = _make_project(stars=50000)
        scored = ProjectScorer().score(project)
        assert scored.score > 70

    def test_stale_project_scores_lower(self):
        active = _make_project(
            name="active",
            full_name="u/active",
            last_updated=datetime.now(timezone.utc),
        )
        stale = _make_project(
            name="stale",
            full_name="u/stale",
            last_updated=datetime(2020, 1, 1, tzinfo=timezone.utc),
        )
        active_score = ProjectScorer().score(active).score
        stale_score = ProjectScorer().score(stale).score
        assert active_score > stale_score

    def test_score_breakdown_populated(self):
        scored = ProjectScorer().score(_make_project())
        assert "popularity" in scored.score_breakdown
        assert "activity" in scored.score_breakdown


class TestFilters:
    def test_min_stars_filter(self):
        query = DiscoveryQuery(query="test", min_stars=500)
        projects = [
            _make_project(name="low", full_name="u/low", stars=100),
            _make_project(name="high", full_name="u/high", stars=1000),
        ]
        result = apply_filters(projects, query)
        assert len(result) == 1
        assert result[0].name == "high"

    def test_deduplicate_merges_by_name(self):
        gh = _make_project(source=SourceType.GITHUB, stars=500)
        pypi = _make_project(
            source=SourceType.PYPI,
            full_name="pypi/test-project",
            stars=0,
            url="https://pypi.org/project/test-project/",
        )
        result = deduplicate_projects([gh, pypi])
        assert len(result) == 1
        assert result[0].stars == 500


class TestRankProjects:
    def test_sort_by_stars(self):
        projects = [
            _make_project(name="a", full_name="u/a", stars=100),
            _make_project(name="b", full_name="u/b", stars=5000),
        ]
        ranked = rank_projects(projects, sort_by="stars")
        assert ranked[0].stars == 5000


class TestDiscoveryQuery:
    def test_defaults(self):
        q = DiscoveryQuery(query="machine learning")
        assert SourceType.GITHUB in q.sources
        assert q.max_results == 20

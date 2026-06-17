"""Base class for discovery sources."""

from __future__ import annotations

from abc import ABC, abstractmethod

from os_discovery.models import DiscoveryQuery, Project, SourceType
from os_discovery.utils.http import HttpClient


class DiscoverySource(ABC):
    """Abstract base for platform-specific discovery."""

    source_type: SourceType

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    @abstractmethod
    async def search(self, query: DiscoveryQuery) -> list[Project]:
        """Search this source and return raw project records."""

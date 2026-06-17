"""Discovery source adapters."""

from os_discovery.sources.base import DiscoverySource
from os_discovery.sources.github import GitHubSource
from os_discovery.sources.pypi import PyPISource

__all__ = ["DiscoverySource", "GitHubSource", "PyPISource"]

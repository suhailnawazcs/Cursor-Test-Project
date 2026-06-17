"""Open Source Discovery Agent — find and evaluate open source projects."""

__version__ = "1.0.0"

from os_discovery.agent import DiscoveryAgent
from os_discovery.models import DiscoveryQuery, DiscoveryReport, Project

__all__ = ["DiscoveryAgent", "DiscoveryQuery", "DiscoveryReport", "Project", "__version__"]

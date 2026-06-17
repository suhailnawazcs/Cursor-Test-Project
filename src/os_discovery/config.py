"""Configuration for the discovery agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml


DEFAULT_CONFIG_PATH = Path.home() / ".config" / "osdiscover" / "config.yaml"


@dataclass
class Config:
    github_token: str | None = None
    github_api_url: str = "https://api.github.com"
    pypi_api_url: str = "https://pypi.org/pypi"
    request_timeout: float = 30.0
    max_concurrent_requests: int = 5
    default_max_results: int = 20
    cache_enabled: bool = False
    user_agent: str = "opensource-discovery-agent/1.0"

    @classmethod
    def from_env(cls) -> Config:
        config = cls()
        config.github_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if api_url := os.environ.get("GITHUB_API_URL"):
            config.github_api_url = api_url
        if timeout := os.environ.get("OSDISCOVER_TIMEOUT"):
            config.request_timeout = float(timeout)
        if max_results := os.environ.get("OSDISCOVER_MAX_RESULTS"):
            config.default_max_results = int(max_results)
        return config

    @classmethod
    def load(cls, path: Path | None = None) -> Config:
        config = cls.from_env()
        config_path = path or DEFAULT_CONFIG_PATH
        if not config_path.exists():
            return config
        with config_path.open() as f:
            data = yaml.safe_load(f) or {}
        for key, value in data.items():
            if hasattr(config, key):
                setattr(config, key, value)
        return config

    def headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": self.user_agent,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.github_token:
            headers["Authorization"] = f"Bearer {self.github_token}"
        return headers


def get_config(path: Path | None = None) -> Config:
    return Config.load(path)

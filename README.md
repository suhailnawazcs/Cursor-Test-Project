# Open Source Discovery Agent

An intelligent Python agent for discovering, scoring, and comparing open source projects across **GitHub** and **PyPI**.

## Features

- **Multi-source discovery** — Search GitHub repositories and PyPI packages in parallel
- **Intelligent scoring** — Rank projects by popularity, activity, community health, license, and metadata
- **Flexible filtering** — Filter by language, stars, license, and topics
- **Rich CLI** — Beautiful terminal output with tables and detailed reports
- **JSON export** — Export discovery reports for automation pipelines
- **Compare mode** — Side-by-side comparison of multiple projects

## Quick Start

### Install

```bash
cd "Cursor Test Project"
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Search for projects

```bash
# Search GitHub and PyPI
osdiscover search "async web framework"

# GitHub only, Python projects with 1000+ stars
osdiscover search "machine learning" --source github --language Python --min-stars 1000

# Export results as JSON
osdiscover search "redis client" -n 10 --json-out results.json
```

### Get a recommendation

```bash
osdiscover recommend "task queue python" --language Python
```

### Compare projects

```bash
osdiscover compare fastapi flask django
```

## Scoring Model

Each project receives a score from 0–100 based on weighted factors:

| Factor      | Weight | Description                                      |
|-------------|--------|--------------------------------------------------|
| Popularity  | 30%    | GitHub stars (log scale) or PyPI package presence |
| Activity    | 25%    | Recency of last update or release                |
| Community   | 20%    | Forks, issues, classifiers                       |
| License     | 15%    | Permissive licenses score highest                |
| Metadata    | 10%    | Description, topics, language completeness       |

## Configuration

Optional config file at `~/.config/osdiscover/config.yaml`:

```yaml
github_token: ghp_xxxxxxxxxxxx   # optional — raises GitHub API rate limits
default_max_results: 20
request_timeout: 30.0
```

Set `GITHUB_TOKEN` or `GH_TOKEN` in your environment as an alternative to the config file.

See `config.example.yaml` for all options.

## CLI Reference

```
Usage: osdiscover [OPTIONS] COMMAND [ARGS]...

Commands:
  search      Search for open source projects matching QUERY
  recommend   Get a single top recommendation for QUERY
  compare     Compare multiple projects by searching for each

Search options:
  -s, --source [github|pypi]   Limit to specific sources (repeatable)
  -l, --language TEXT          Filter by programming language
  --min-stars INTEGER          Minimum GitHub stars
  --license TEXT               Allowed SPDX license IDs (repeatable)
  --topic TEXT                 Required GitHub topics (repeatable)
  -n, --max-results INTEGER    Max results to return
  --sort [score|stars|updated] Sort order
  -v, --verbose                Show detailed project info
  --json-out PATH              Export report as JSON
  --config PATH                Config file path
```

## Python API

```python
import asyncio
from os_discovery import DiscoveryAgent, DiscoveryQuery, SourceType

agent = DiscoveryAgent()
query = DiscoveryQuery(
    query="distributed cache",
    sources=[SourceType.GITHUB],
    language="Go",
    min_stars=500,
    max_results=10,
)

report = asyncio.run(agent.discover(query))
for project in report.projects:
    print(f"{project.full_name}: {project.score}/100 — {project.url}")
```

## Project Structure

```
src/os_discovery/
├── agent.py          # Main orchestrator
├── cli.py            # Command-line interface
├── config.py         # Configuration loading
├── display.py        # Rich terminal output
├── models.py         # Pydantic data models
├── sources/
│   ├── github.py     # GitHub API adapter
│   └── pypi.py       # PyPI search adapter
└── analysis/
    ├── scorer.py     # Multi-factor scoring engine
    └── filters.py    # Query filters and deduplication
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT

# nba-data-scout

Event-driven web crawler that discovers and catalogs data sources through intelligent, human-guided exploration. While optimized for NBA.com, the architecture is site-agnostic and can discover endpoints on any website.

## Overview

`nba-data-scout` is a Python library designed to discover and catalog NBA.com data sources through a modular, event-driven architecture. The library systematically crawls NBA.com, identifies endpoints, and catalogs them for use by library developers and data scientists.

**Key Innovation**: Event-driven architecture with immutable event log provides complete observability, full decoupling, and powerful debugging capabilities for discovery workflows.

## What This Library Will Do (When Code Complete)

### 🔍 Core Functionality
- **Endpoint Discovery**: Systematically crawl websites to identify data endpoints (APIs, JSON files, Next.js embedded data)
- **Event-Driven Architecture**: All components communicate through immutable event log for full observability
- **Data Source Cataloging**: Build structured indexes of discovered endpoints with metadata, schemas, and relationships
- **Pattern Detection**: Automatically identify and deduplicate URL patterns to avoid crawling 13,500+ semi-duplicates
- **Parser Agnostic**: Swappable discovery engines (BeautifulSoup, Playwright) adapt to different website requirements
- **Human-Guided Crawling**: Iterative discovery with configurable depth and filtering prevents wasteful web crawls

### 🏗️ Architecture

The library uses an **event-driven architecture** with 7 distinct layers that communicate via an immutable event log:

```
Layer 1: Event Infrastructure - Foundation pub/sub event log
Layer 2: Discovery - Engines fetch content from websites
Layer 3: Content Inspection - Inspectors analyze content and extract information
Layer 4: URL Filter & Deduplication - Pattern detection and filtering
Layer 5: Catalog (Discovery Index) - Structured index of discovered data sources
Layer 6: Execution - Orchestration, queue management, rate limiting
Layer 7: Observability - Progress monitoring, event replay, catalog export
```

**Event-Driven Benefits**:
- ✅ **Full Observability**: Every discovery action captured as immutable event
- ✅ **Complete Decoupling**: No direct dependencies between components
- ✅ **Debugging**: Replay event log to understand what happened
- ✅ **Testability**: Components have single responsibilities with public APIs

**Example Event Flow**:
```python
# Scout orchestrates components via EventLog
scout = Scout(config)  # Wires all components together

# 1. Engine publishes events
playwright_engine.discover(url)
→ crawl.started → dom.loaded → network.responded

# 2. Inspectors consume and publish
html_inspector.on_dom_loaded(event)
→ link.discovered (from <a> tags)

nextdata_inspector.on_dom_loaded(event)
→ next_data.discovered → link.discovered (from __NEXT_DATA__)

# 3. Filter decides what to crawl
url_filter.on_link_discovered(event)
→ url.accepted (or url.filtered with reason)

# 4. Catalog builds index
catalog.on_link_discovered(event)
catalog.on_network_responded(event)
→ Structured discovery index

# 5. Export results
scout.export_catalog()  # Human-readable discoveries
scout.export_events('events.jsonl')  # Complete event history
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for complete technical details.

### 🔧 Discovery Engines

**BeautifulSoup Engine** - Fast, lightweight static HTML parsing
- Extract links from `<a>`, `<script>`, `<link>` tags
- Parse Next.js `__NEXT_DATA__` embedded JSON
- Find API endpoints in JavaScript code
- Best for: Initial exploration, static content

**Playwright Engine** - Full browser automation with network interception
- Capture all network traffic (fetch/XHR calls)
- Intercept API requests not visible in HTML
- Execute JavaScript and wait for dynamic content
- Best for: NBA.com and modern JavaScript sites

**Why Both?**: NBA.com loads most APIs via JavaScript fetch/XHR (not HTML links). Playwright captures these network requests, while BeautifulSoup provides fast initial exploration.

### 🎯 Content Inspectors

**HTMLLinkInspector** - Extract links from HTML elements (`<a>`, `<script>`, `<link>`)

**NextDataInspector** - Extract `__NEXT_DATA__` from Next.js pages and recursively find embedded API URLs
- NBA.com-specific: Page props often contain API endpoints

**JavaScriptInspector** - Pattern match API endpoints from JavaScript code
- Regex patterns for `fetch()`, `axios.get()`, API config objects

### 📊 Use Cases

**For Open Source Library Developers**
- Discover API endpoints for integration (e.g., `nba_api` maintainers)
- Identify new or changed endpoints
- Document API structure and response schemas
- Works on any website - not just NBA.com

**For Data Scientists**
- Catalog available data sources before building pipelines
- Understand data structure and relationships
- Find JSON APIs that power modern JavaScript sites

**For Web Scraping Projects**
- Map website data architecture systematically
- Identify URL patterns to avoid crawling duplicates
- Build comprehensive endpoint documentation

### 🚀 Example Usage (Planned)

**Pass 1: Catalog the Main Page**
```python
from nba_data_scout import Scout, ScoutConfig

# Option 1: Direct config
scout = Scout(
    seed_urls=["https://www.nba.com"],
    config=ScoutConfig(
        max_depth=0,  # Only catalog main page
        follow_links=False
    )
)

# Option 2: Load from config files (YAML + .env)
scout = Scout(seed_urls=["https://www.nba.com"])  # Uses config/scout_config.yaml + .env

# Option 3: Custom config file paths
scout = Scout(
    seed_urls=["https://www.nba.com"],
    config_path="config/custom.yaml",
    env_path=".env.production"
)

catalog = await scout.discover()
catalog.to_json("pass1_main_page.json")
```

**Configuration Options**:
- **YAML files** - Version-controlled defaults (e.g., `config/scout_config.yaml`)
- **.env files** - Environment-specific overrides (gitignored)
- **Environment variables** - Runtime overrides (`SCOUT_*` variables)
- **Priority**: env vars > .env > YAML > defaults

**Pass 2: Human Review & Selection**
- Developer reviews `pass1_main_page.json`
- Identifies interesting patterns (`/stats/`, `core-api.nba.com`, `.json`)
- Creates allowlist for targeted crawl

**Pass 3: Targeted Crawl**
```python
scout = Scout(
    seed_urls=["https://www.nba.com"],
    config=ScoutConfig(
        max_depth=1,
        follow_links=True,
        url_allowlist=[
            r".*\/stats\/.*",
            r".*core-api\.nba\.com.*",
            r".*\.json$"
        ],
        url_blocklist=[
            r".*\/teams\/\d+\/players\/\d+.*"  # Skip pattern duplicates
        ]
    )
)

catalog = await scout.discover()
catalog.to_json("pass3_targeted.json")
```

**Benefits**:
- ✅ Avoid crawling 13,500+ semi-duplicate URLs
- ✅ Human-guided discovery focuses on valuable endpoints
- ✅ Catalog stays clean and maintainable
- ✅ Developer maintains control at each step

**Works on Any Website**:
```python
# Discover ESPN API endpoints
scout = Scout(seed_urls=["https://www.espn.com"], ...)

# Discover any Next.js site's data layer
scout = Scout(seed_urls=["https://example-nextjs-site.com"], ...)
```

### 📈 Observability Features

**Progress Monitoring** - Real-time metrics via event subscription
```python
monitor = ProgressMonitor(event_log)
await scout.discover(['https://nba.com'])

# Output (real-time):
# 📊 Progress: 1 crawled | 47 discovered | 12 filtered | 0 errors
# 📊 Progress: 2 crawled | 89 discovered | 23 filtered | 0 errors
```

**Event Log Replay** - Debug by replaying historical events
```python
# Replay all failures to understand what went wrong
for event in event_log.replay(['crawl.failed', 'next_data.parse_failed']):
    print(f"{event.timestamp} | {event.event_type} | {event.data}")
```

**Discovery Index Export** - Structured, human-readable catalog
```python
discoveries = scout.export_catalog()
print(f"📁 Total discoveries: {len(discoveries)}")

# Group by content type
# Output:
#   application/json: 23
#   text/html: 18 (includes Next.js pages with __NEXT_DATA__)
#   text/javascript: 6
```

### 🔑 Key Features

- **Immutable Event Log**: Complete system history for debugging and replay
- **Decoupled Components**: Components only interact via events
- **Pattern Detection**: Identify ONE representative URL per pattern (e.g., `/teams/{id}/stats`)
- **Response Analysis**: Capture schemas and metadata for discovered endpoints
- **Multiple Discovery Modes**:
  - Traditional link crawling (`<a href="">`)
  - Network request analysis (fetch/XHR calls via Playwright)
  - Next.js `__NEXT_DATA__` extraction
  - JavaScript API pattern matching
- **Flexible Filtering**: Allowlist/blocklist patterns, domain restrictions, static asset filtering
- **Rate Limiting**: Respectful crawling with throttling and exponential backoff
- **Export Formats**: JSON catalog (JSONL event log for debugging)

### 🧪 NBA.com-Specific Patterns

Based on `nba_api` development experience:

- `core-api.nba.com/cp/api/v1.9/feeds/*` - Game feeds, schedules
- `cdn.nba.com/static/json/liveData/*` - Live data, scoreboards
- `content-api-prod.nba.com/public/1/*` - Content API
- `__NEXT_DATA__` contains page props with API URLs


### 🧪 Testing Strategy

- **Unit Tests**: Test individual components in isolation (all methods are public and testable)
- **Integration Tests**: Verify crawler functionality against live websites
- **Event Log Testing**: Replay events to verify component behavior
- **Pattern Detection Tests**: Ensure URL deduplication works correctly

**Note**: This library focuses on discovery and cataloging. Testing the reliability of discovered endpoints is the responsibility of end users.

## Development Status

**Status**: 🏗️ **In Development - Architecture Complete**

The architecture is finalized. Next step: Implementation of core components.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - Complete technical architecture with code examples
- [docs/COMMITS.md](docs/COMMITS.md) - Commit message guidelines
- [CONTRIBUTING.md](CONTRIBUTING.md) - Contribution guidelines and development setup
- [examples/EXAMPLES.md](examples/EXAMPLES.md) - Working examples and alternative approaches

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on:
- Commit message conventions (Conventional Commits)
- Code style requirements
- Testing expectations
- Pull request process

## License

MIT License - See LICENSE file for details

# NBA Data Scout - Claude Context

## Project Overview

**nba-data-scout** is an intelligent web crawler that discovers and catalogs NBA.com data sources for incorporation into open source programmatic libraries like `nba_api`.

## Architecture

Event-driven architecture with 7 layers communicating via an immutable event log:

1. **Event Infrastructure** - Pub/sub event log (append-only, immutable)
2. **Discovery** - Engines (BeautifulSoup, Playwright) fetch content
3. **Content Inspection** - Inspectors extract links, Next.js data, API endpoints
4. **URL Filter & Deduplication** - Pattern detection to avoid crawling duplicates
5. **Catalog** - Index of discovered data sources
6. **Execution** - Orchestration, queue management, rate limiting
7. **Observability** - Progress monitoring, event replay, catalog export

See `docs/architecture.md` for detailed architecture documentation.

## Concurrency Model

- **Single-threaded async/await** using `asyncio`
- No multi-threading or multi-processing
- Concurrency via cooperative multitasking (I/O-bound operations)
- `asyncio.Semaphore` limits concurrent requests (default: 5)
- Rate limiting with configurable delays between requests

**Performance characteristics**:
- Excellent for I/O-bound web crawling
- Single CPU core only (no parallelism)
- Respectful crawling is the goal, not maximum speed

## Tech Stack

- Python 3.13+
- Poetry for dependency management
- asyncio for concurrency
- Playwright for browser automation
- PyYAML for configuration management
- Planned: BeautifulSoup, aiohttp

## Development

- Dev dependencies: pytest, pytest-asyncio, pylint, black, flake8, isort, pytest-cov
- Dev container configured (`.devcontainer/`)
- Commit conventions documented in `docs/COMMITS.md`
- Contributing guidelines in `docs/CONTRIBUTING.md`
- **Important**: After adding Playwright dependency, run `sudo poetry run playwright install-deps` to install system libraries (already configured in `post-create-command.sh` for container rebuilds)

### Development Workflow

**Before Committing**:
- Always run `make format` to format code with black and isort
- Always run `make lint` to check code quality (flake8, pylint)
- Run `make test` to ensure all tests pass
- Or use `make check` to run format, lint, and test in one command

**Test-Driven Development (TDD)**:
- Always write tests FIRST before implementation
- Follow the Red-Green-Refactor cycle:
  1. **Red** - Write a failing test that defines desired behavior
  2. **Green** - Write minimal code to make the test pass
  3. **Refactor** - Improve code quality while keeping tests green (run `make format && make lint` here)
- Tests live in `tests/` directory mirroring `src/` structure
- Use pytest for all testing

**Code Style Guidelines**:
- Avoid private methods (`_method_name`) as much as possible - prefer small, testable public methods
- Write docstrings for:
  - Public APIs (classes, functions, methods users will call)
  - Complex logic that needs explanation
  - Non-obvious behavior or algorithms
  - **Test files with multiple test classes**: Include a module docstring that explains how tests are organized by feature/concern
- Skip docstrings for:
  - Self-explanatory code with clear names and type hints
  - Simple properties/getters
  - Test functions (the test name explains it)
  - Dataclasses with obvious fields
- Format: Use Google-style docstrings with Args, Returns, Raises sections when needed
- **No emojis**: Do not use emojis in code, comments, documentation, or any output

**Git Guidelines**:
- Keep commits clean and focused - one logical change per commit
- Stage only related files together
- Follow conventional commits format (see docs/contributing.md)

## Current State

**Completed:**
- ✅ Layer 1: Event Infrastructure
  - Event dataclass (immutable, frozen, UTC timestamps)
  - EventLog (unified pub/sub + storage interface)
    - EventLog ABC (abstract base class)
    - InMemoryEventLog (in-memory storage with pub/sub)
    - FileEventLog (durable JSONL storage with pub/sub)
    - FakeEventLog (test double for testing isolation)
  - BlobStore (content-addressable storage for large content)
    - SHA256-based deduplication (same content = same hash)
    - 2-char prefix sharding (prevents filesystem slowdown)
    - Automatic size-based threshold (4KB)
    - Structured references with metadata (hash, path, content_type, size)
    - Idempotent writes (safe to store same content multiple times)
  - 65 tests (4 Event + 40 EventLog + 17 BlobStore + 4 BlobStore integration), 10/10 pylint score

- ✅ Layer 2: Discovery Engines (Partial)
  - DiscoveryEngine ABC (abstract base class for all engines)
  - PlaywrightEngine (browser automation + network interception)
    - Implements DiscoveryEngine ABC
    - Publishes events: crawl.started, dom.loaded, network.requested, crawl.completed, crawl.failed
    - Integrated with BlobStore for large HTML (>4KB stored externally)
    - Backward compatible (works with or without BlobStore)
    - 15 unit tests (public API + blob integration)
    - 9 integration tests (real browser + blob storage)
    - 10/10 pylint score

- ✅ Layer 3: Content Inspection (Complete)
  - DOMInspector ABC (base class for DOM-based inspectors)
    - Handles both inline HTML and blob references automatically
    - Integrated with BlobStore for retrieving large content
  - HTMLLinkInspector (discover links from HTML)
    - Subscribes to dom.loaded events
    - Inspects <a href>, <script src>, <link href> tags
    - Publishes link.discovered events with source metadata
    - Registry pattern (LINK_INSPECTORS) for extensibility
    - 14 unit tests, 100% coverage, 10/10 pylint score
  - NextDataInspector (extract Next.js __NEXT_DATA__ blocks)
    - Handles multiple __NEXT_DATA__ blocks per page
    - Integrated with BlobStore for large JSON data (>4KB stored externally)
    - Backward compatible (works with or without BlobStore)
    - 15 unit tests, 10/10 pylint score
  - JavaScriptInspector (discover links from JavaScript)
    - Discovers fetch() calls, absolute URLs, relative API paths
    - Parses inline <script> tags for URLs
    - Regex patterns for /api/, /v1/, *.json endpoints
    - Automatic URL resolution (relative to absolute)
    - Publishes link.discovered events (consistent with HTMLLinkInspector)
    - Deduplication of discovered URLs
    - 15 unit tests, 10/10 pylint score

- ✅ Layer 4: URL Filter & Classification (Complete)
  - URLClassifier (categorize discovered links)
    - Configuration-based classification (YAML config file)
    - API endpoint detection (domains, paths, extensions)
    - CDN content classification (images, videos, static assets)
    - Ignore rules for social media and external services
    - Publishes api.discovered and cdn.discovered events
    - External configuration at config/url_classification.yaml
    - Tunable without code changes (add domains/patterns/extensions)
    - Regex-based patterns for precise URL matching
    - 18 unit tests, 93% coverage, 10/10 pylint score

- ✅ Layer 6: Execution - Scout Orchestrator (Partial)
  - Scout (high-level API that wires all components together)
    - Simple API: `Scout(seed_urls, config).discover()`
    - Auto-creates EventLog, BlobStore, Engine, Inspectors, Classifier
    - Configuration-driven architecture (YAML + .env + environment variables)
    - Component registries (ENGINES, INSPECTORS) for extensibility
    - Dynamic component loading based on config
    - 28 unit tests, 100% coverage, 10/10 pylint score
  - ScoutConfig (flexible configuration system)
    - YAML files for version-controlled defaults (config/scout_config.yaml)
    - .env files for environment-specific overrides (gitignored)
    - Environment variables for runtime overrides (SCOUT_* variables)
    - Priority: env vars > .env > YAML > defaults
    - Validation for engines, inspectors, and settings
    - 16 unit tests, 98% coverage, 10/10 pylint score
  - **Still needed**: Queue management, link following, rate limiting, deduplication

**Next Steps (Phase 1):**
- Layer 5: Catalog (index of discovered data sources)
  - API catalog with metadata (URL, source, discovered_from)
  - Deduplication and grouping
  - Export to JSON/CSV
- Layer 6: Execution (complete remaining features)
  - Queue management for discovered links
  - Link following with depth control
  - Deduplication filtering (pattern-based)
  - Rate limiting and respectful crawling
- Layer 7: Observability (progress monitoring, catalog export)
  - Progress tracking and metrics
  - Event replay for debugging
  - Catalog export and reporting

**Future Roadmap:**
- **Phase 2/3:** Layer 2: BeautifulSoupEngine (static HTML fetching - deferred)

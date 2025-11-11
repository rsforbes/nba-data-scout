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

## Clean Architecture Principles

**CRITICAL: Always follow these principles when writing or modifying code:**

### Dependency Inversion
- **Depend on abstractions, not concrete implementations**
- Use abstract base classes (`EventLog`, `DiscoveryEngine`, `DOMInspector`)
- Pass interfaces in constructors, not concrete classes
- Example: `URLProcessor(event_log: EventLog)` NOT `URLProcessor(event_log: FileEventLog)`

### Single Responsibility
- **Each class has ONE reason to change**
- `PlaywrightEngine` - Browser automation only
- `HTMLURLInspector` - Extract links only
- `URLProcessor` - Process URLs (dedupe + filter) only
- If a class does two things, split it into two classes

### Event-Driven Decoupling
- **Components ONLY communicate via events**
- NO direct method calls between layers
- NO shared state between components
- Subscribe to events, publish events, nothing else
- Example: Inspector publishes `url.discovered`, Filter subscribes and publishes `url.accepted`

### Testability First
- **Every component must be testable in isolation**
- Use `FakeEventLog` for unit tests (fast, no I/O)
- Use `InMemoryEventLog` for integration tests
- NO concrete dependencies that can't be mocked
- Tests should run in milliseconds, not seconds

### Configuration Over Code
- **Behavior driven by external config files**
- NO hardcoded URLs, patterns, or rules
- Use YAML for configuration (`config/` directory)
- Use `.env` for environment-specific settings
- Make it tunable without code changes

### Immutability
- **Events are immutable facts**
- Use `@dataclass(frozen=True)` for events
- NO modifying events after creation
- NO mutable shared state between components
- Pure functions wherever possible

### Clear Layer Boundaries
- **Don't skip layers or create shortcuts**
- Discovery → Inspection → Filtering → Catalog
- Each layer only knows about the layer below (via events)
- NO "god objects" that do everything
- NO circular dependencies

**Anti-Patterns to Avoid:**
- ❌ Direct method calls between components
- ❌ Passing concrete classes instead of interfaces
- ❌ Hardcoded configuration values
- ❌ Mutable shared state
- ❌ Components that do multiple unrelated things
- ❌ Tests that require actual files/network/database

**When Adding New Features:**
1. Identify which layer it belongs to
2. Define events it consumes and publishes
3. Write tests FIRST using `FakeEventLog`
4. Implement using abstract interfaces
5. Wire it up in `Scout` orchestrator
6. Add configuration in YAML if needed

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

**File Paths and Output Directories**:
- **For examples/scripts**: Use `Path(__file__).parent / "output"`
  - Creates output in same directory as the script (predictable location)
  - Example: `examples/basic_crawl.py` → `examples/output/`
  - Already gitignored via `examples/output/*`
  - Consistent regardless of where user runs from
- **For Scout API usage**: Output determined by config (`scout_output/` by default)
  - Configured in `config/scout_config.yaml`: `output_dir: "./scout_output"`
  - Uses `Path.cwd()` for flexibility in programmatic usage
  - Gitignored at project root
- **For tests**: Use `tmp_path` fixture (pytest) or `tempfile.TemporaryDirectory()`
  - Automatic cleanup after tests
  - Isolated test runs
- **NEVER**: Create arbitrary output directories without gitignoring them
- **Why**: Predictable output locations, clean git status, easy cleanup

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
  - HTMLURLInspector (discover links from HTML)
    - Subscribes to dom.loaded events
    - Inspects <a href>, <script src>, <link href> tags
    - Publishes url.discovered events with source metadata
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
    - Publishes url.discovered events (consistent with HTMLURLInspector)
    - Deduplication of discovered URLs
    - 15 unit tests, 10/10 pylint score

- ✅ Layer 4: URL Filter & Classification (Complete)
  - URLProcessor (single owner of URL acceptance decisions)
    - Combines deduplication + filtering in one component
    - Deduplication first (fail fast on duplicates)
    - Filtering second (only for unique URLs)
    - Configuration-based rejection patterns (YAML config file)
    - Publishes url.duplicate, url.rejected, url.accepted events
    - External configuration at config/url_processor.yaml
    - Tunable without code changes (add/remove rejection patterns)
    - Case-insensitive pattern matching for filters
    - Case-sensitive deduplication
    - 16 unit tests, 100% coverage, 10/10 pylint score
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
    - Auto-creates EventLog, BlobStore, Engine, Inspectors, Processor, Classifier
    - Configuration-driven architecture (YAML + .env + environment variables)
    - Component registries (ENGINES, INSPECTORS) for extensibility
    - Dynamic component loading based on config
    - Link following with depth tracking and queue management
      - Respects follow_links config setting (enable/disable link following)
      - Respects max_depth config setting (controls crawl depth)
      - Depth tracking: maintains url_depths dict (url -> depth)
      - Crawl queue: FIFO queue of URLs to crawl
      - Parent-child depth calculation: child_depth = parent_depth + 1
      - Seed URLs start at depth 0
      - Subscribes to url.accepted (if URLProcessor enabled) or url.discovered
      - Prevents duplicate crawling with queued_urls set
      - Event-driven: no polling, responds to url.accepted/url.discovered events
    - 34 unit tests (28 core + 6 link following), 100% coverage, 10/10 pylint score
  - ScoutConfig (flexible configuration system)
    - YAML files for version-controlled defaults (config/scout_config.yaml)
    - .env files for environment-specific overrides (gitignored)
    - Environment variables for runtime overrides (SCOUT_* variables)
    - Priority: env vars > .env > YAML > defaults
    - Validation for engines, inspectors, and settings
    - 16 unit tests, 98% coverage, 10/10 pylint score
  - **Still needed**: Rate limiting and respectful crawling

**Next Steps (Phase 1):**
- Layer 5: Catalog (index of discovered data sources)
  - API catalog with metadata (URL, source, discovered_from)
  - Deduplication and grouping
  - Export to JSON/CSV
- Layer 6: Execution (complete remaining features)
  - Rate limiting and respectful crawling
  - Concurrent request limiting with semaphores
- Layer 7: Observability (progress monitoring, catalog export)
  - Progress tracking and metrics
  - Event replay for debugging
  - Catalog export and reporting

**Future Roadmap:**
- **Phase 2/3:** Layer 2: BeautifulSoupEngine (static HTML fetching - deferred)

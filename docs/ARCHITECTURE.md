# NBA Data Scout - Architecture

`nba-data-scout` is designed to discover and catalog NBA.com data sources through a modular, event-driven architecture. The library systematically crawls NBA.com, identifies endpoints, and catalogs them for use by library developers and data scientists.

## Event-Driven Architecture

The discovery system uses an **event-driven architecture** where all components communicate through an immutable event log. This architectural approach provides full observability, complete decoupling, and powerful debugging capabilities while enabling flexible, scalable discovery workflows.

**Core Principles**:

1. **Immutable Event Log**: Every discovery action is captured as an immutable event, providing complete system history
2. **Decoupled Components**: Components only interact via events - no direct dependencies between engines, inspectors, filters, or catalog
3. **Parser Agnostic**: Swappable discovery engines (BeautifulSoup, Playwright, etc.) adapt to different website requirements
4. **Iterative Discovery**: Human-guided crawling with configurable depth and filtering prevents wasteful web crawls
5. **Pattern Detection**: Automatically identify and deduplicate URL patterns to avoid crawling 13,500+ semi-duplicates
6. **Response Analysis**: Capture schemas and metadata for discovered endpoints including Next.js embedded data
7. **Respectful Crawling**: Rate limiting and configurable politeness to avoid overloading target servers

## Clean Architecture Principles

This project follows **Clean Architecture** principles to ensure maintainability, testability, and flexibility:

### 1. Dependency Inversion
- **High-level modules don't depend on low-level modules** - Both depend on abstractions
- Example: `Scout` depends on `EventLog` (abstract interface), not `FileEventLog` (concrete implementation)
- Example: Inspectors depend on `EventLog` interface, not specific implementations
- Benefits: Swappable components (in-memory vs file vs Kafka), easier testing with fakes

### 2. Single Responsibility Principle
- **Each component has one reason to change**
- `PlaywrightEngine` - Only handles browser automation and content fetching
- `HTMLURLInspector` - Only extracts links from HTML
- `URLProcessor` - Only processes URLs (deduplication + filtering)
- Benefits: Easier to understand, test, and modify in isolation

### 3. Event-Driven Decoupling
- **Components communicate only through events** - No direct dependencies
- Inspectors don't know about engines, filters don't know about inspectors
- New components can be added without modifying existing code
- Benefits: True plug-and-play architecture, independent evolution of components

### 4. Testability by Design
- **All components can be tested in isolation**
- Abstract interfaces (`EventLog`, `DiscoveryEngine`) enable test doubles
- `FakeEventLog` for fast unit tests without I/O
- `InMemoryEventLog` for integration tests without files
- Benefits: Fast test suite, reliable CI/CD, confidence in refactoring

### 5. Configuration Over Code
- **Behavior driven by external configuration, not hardcoded**
- URL processing rules in `config/url_processor.yaml` (rejection patterns + dedupe rules)
- Classification rules in `config/url_classification.yaml`
- Scout settings in `config/scout_config.yaml` and `.env`
- Benefits: Tune behavior without code changes, environment-specific configs

### 6. Immutability and Event Sourcing
- **Events are immutable facts** - Never modified after creation
- Complete audit trail of all discovery actions
- Replay events for debugging and analysis
- Rebuild state from event history
- Benefits: Reproducible bugs, time-travel debugging, audit compliance

### 7. Separation of Concerns
- **Clear boundaries between layers**
- Discovery (Layer 2) only fetches content
- Inspection (Layer 3) only analyzes content
- Filtering (Layer 4) only makes decisions about crawling
- Catalog (Layer 5) only organizes discoveries
- Benefits: Changes in one layer don't cascade to others

**Why This Matters:**
- New inspectors can be added without touching existing code
- Discovery engines can be swapped (Playwright → Selenium) without breaking inspectors
- Testing is fast (unit tests run in milliseconds with `FakeEventLog`)
- Debugging is powerful (replay events to reproduce issues)
- Configuration changes don't require code deployment

## Architecture

The architecture consists of **7 layers** that communicate via the event log:

**Layer 1: Event Infrastructure** - Foundation pub/sub event log
- Event Types - Domain events, signal events, and completion events
- Event Log - Append-only record of all discoveries

**Layer 2: Discovery** - Engines fetch content from websites
- Discovery Engines - BeautifulSoup and Playwright engines publish raw content events

**Layer 3: Content Inspection** - Inspectors analyze content and extract information
- HTMLURLInspector - Extracts links from HTML elements
- NextDataInspector - Extracts `__NEXT_DATA__` from Next.js pages
- JavaScriptInspector - Extracts API endpoints from JavaScript code

**Layer 4: URL Filter & Deduplication** - Filters decide what to crawl based on rules and patterns
- URL Filter & Deduplication - Pattern detection and semi-duplicate filtering

**Layer 5: Catalog (Discovery Index)** - Indexes what Scout has discovered
- Catalog - Event consumer that builds structured index of discovered data sources

**Layer 6: Execution** - Coordinates components and manages crawling workflow
- Orchestration (Scout) - Wires all components together via EventLog
- Crawl Queue Management - Manages URL queue and depth limits
- Rate Limiting - Throttles requests to respect target servers

**Layer 7: Observability** - Monitoring and progress tracking
- Progress Monitoring - Real-time metrics via event subscription
- Event Log Analysis - Replay and debug using immutable event history
- Discovery Index Export - Human-readable view of discoveries

### Layer 1: Event Infrastructure

#### Event Types

**Event Classification** (EDA Taxonomy):

Events follow Event-Driven Architecture best practices and are classified as:

- **Domain Events** (Event-Carried State Transfer): Rich events carrying complete state information. Examples: `dom.loaded`, `url.discovered`, `next_data.discovered`, `pattern.detected`, `url.filtered`, `url.accepted`
- **Signal Events** (Environmental observations): Lightweight notifications about external occurrences. Examples: `crawl.started`, `network.requested`, `network.responded`
- **Completion Events** (Terminal states): Events marking process end. Examples: `crawl.completed`, `crawl.failed`

All events are:
- ✅ **Immutable** - Facts about what happened, never modified
- ✅ **Self-contained** - Carry complete state (no queries needed)
- ✅ **Decoupled** - Publishers don't know subscribers
- ✅ **Past tense** - Clear indication of completed actions

**Event Types** (Immutable Facts - Past Tense):

```python
# Engine events (what happened during crawl)
'crawl.started'        # {'url': '...', 'engine': 'playwright'}
'crawl.completed'      # {'url': '...', 'duration_ms': 1234}
'crawl.failed'         # {'url': '...', 'error': '...'}

# Network events (Playwright)
'network.requested'    # {'url': '...', 'method': 'GET', 'resource_type': 'fetch'}
'network.responded'    # {'url': '...', 'status': 200, 'content_type': '...'}

# DOM events
'dom.loaded'           # {'url': '...', 'html_length': 50000}

# Inspector events (what was discovered)
'url.discovered'      # {'url': '...', 'source': 'html_a_tag', 'discovered_from': '...'}
'next_data.discovered' # {'url': '...', 'data': {...}}
'next_data.parse_failed'  # {'url': '...', 'error': '...'}

# Filter events (decisions made)
'url.filtered'         # {'url': '...', 'reason': 'blocked_domain'}
'url.accepted'         # {'url': '...'}

# Pattern events
'pattern.detected'     # {'pattern': '/teams/{id}/stats', 'example': '...'}
'url.skipped'          # {'url': '...', 'reason': 'pattern_limit', 'pattern': '...'}
```

**Sample Event Log Output using ([JSON Lines](https://jsonlines.org/))**

```json
{"timestamp": "2025-10-01T10:00:00Z", "type": "crawl.started", "data": {"url": "nba.com", "engine": "playwright"}}
{"timestamp": "2025-10-01T10:00:01Z", "type": "network.requested", "data": {"url": "core-api.nba.com/v1/...", "method": "GET"}}
{"timestamp": "2025-10-01T10:00:02Z", "type": "network.responded", "data": {"url": "core-api.nba.com/v1/...", "status": 200}}
{"timestamp": "2025-10-01T10:00:03Z", "type": "dom.loaded", "data": {"url": "nba.com", "html_length": 45000}}
{"timestamp": "2025-10-01T10:00:03Z", "type": "url.discovered", "data": {"url": "nba.com/stats", "source": "html_link"}}
{"timestamp": "2025-10-01T10:00:03Z", "type": "url.accepted", "data": {"url": "nba.com/stats"}}
{"timestamp": "2025-10-01T10:00:03Z", "type": "crawl.completed", "data": {"url": "nba.com"}}
```

#### Event Infrastructure Components

The event infrastructure consists of two core components:

**1. Event (Immutable Data)**
```python
@dataclass(frozen=True)
class Event:
    timestamp: datetime  # UTC timezone-aware
    event_type: str      # e.g., 'crawl.started', 'url.discovered'
    data: Dict[str, Any] # Event-specific data
```

**2. EventLog (Unified Pub/Sub + Storage)**

EventLog combines pub/sub notifications with durable storage in a single interface. This unified approach matches real-world event systems like Kafka, Redis Streams, and AWS Kinesis.

```python
class EventLog(ABC):
    @abstractmethod
    def append(self, event_type: str, data: dict) -> None:
        """Append event to log and notify subscribers"""
        pass

    @abstractmethod
    def subscribe(self, event_type: str, handler: Callable[[Event], None]) -> None:
        """Subscribe to future events of a specific type"""
        pass

    @abstractmethod
    def replay(self, event_types: Optional[List[str]] = None) -> Generator[Event, None, None]:
        """Replay historical events, optionally filtered by type"""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close and cleanup resources"""
        pass

    def supports_replay(self) -> bool:
        """Check if this implementation supports event replay"""
        return True
```

**Implementations:**

**InMemoryEventLog** - In-memory storage with pub/sub (for dev/testing)
```python
class InMemoryEventLog(EventLog):
    def __init__(self):
        self._events: List[Event] = []
        self._subscribers: dict[str, List[Callable[[Event], None]]] = defaultdict(list)

    def append(self, event_type: str, data: dict) -> None:
        event = Event(datetime.now(timezone.utc), event_type, data)
        self._events.append(event)

        # Notify subscribers (push)
        for handler in self._subscribers.get(event_type, []):
            handler(event)
```

**FileEventLog** - Durable JSONL storage with pub/sub (for persistence)
```python
class FileEventLog(EventLog):
    def __init__(self, filepath: str):
        self.filepath = Path(filepath)
        self._subscribers: dict[str, List[Callable]] = defaultdict(list)
        self._file = self.filepath.open("a", encoding="utf-8")

    def append(self, event_type: str, data: dict) -> None:
        event = Event(datetime.now(timezone.utc), event_type, data)

        # Write to file (durable storage)
        event_dict = {
            "timestamp": event.timestamp.isoformat(),
            "event_type": event.event_type,
            "data": event.data,
        }
        self._file.write(json.dumps(event_dict) + "\n")
        self._file.flush()

        # Notify subscribers (push)
        for handler in self._subscribers.get(event_type, []):
            handler(event)
```

**Benefits of Unified Interface:**
- Single abstraction combines pub/sub + storage (matches Kafka, Redis Streams, Kinesis)
- Swappable backends (in-memory, file, SQLite, Kafka, Redis) without changing code
- Simpler API - one object instead of two
- Easier to test - single interface to mock
- Production-ready patterns from day one

**Hybrid Pattern: Event Sourcing + Pub/Sub**

This architecture combines two complementary patterns in one interface:

1. **Event Sourcing** - Durable append-only storage
   - Complete history of all events
   - Replay events for debugging/analysis
   - Rebuild state from events after crashes
   - Export to JSONL for archival

2. **Pub/Sub** - Real-time notifications
   - Immediate event delivery to subscribers
   - Avoids polling - components react instantly
   - Decoupled - subscribers don't know about publishers
   - Push-based notifications for real-time processing

**Why Both in One Interface?**
- **Real-time processing** - Components react immediately via pub/sub
- **Historical analysis** - Query past events from the log
- **Crash recovery** - Replay events to rebuild state
- **Debugging** - Reproduce issues by replaying event sequences
- **Audit trail** - Immutable record of all actions

This unified pattern is used by Apache Kafka (streaming + log), Redis Streams (pub/sub + persistence), AWS Kinesis (streaming + storage), and Apache Pulsar (messaging + storage).

**Default Format**: [JSON Lines](https://jsonlines.org/) text format `.jsonl`.
### Layer 2: Discovery

#### Discovery Engines

Discovery engines publish raw content events and consume events (e.g., URLs to crawl) to the EventLog. Engines are pluggable and can be swapped based on the target website's requirements (static HTML vs. JavaScript-heavy sites).

**Default Engine**: [Playwright](https://playwright.dev/) for full network traffic capture and JavaScript execution.

**Example Implementation:**

```python
class DiscoveryEngine(ABC):
    def __init__(self, event_log: EventLog):
        self.log = event_log

    @abstractmethod
    async def discover(self, url: str) -> None:
        """Fetch content and publish events"""
        pass

class BeautifulSoupEngine(DiscoveryEngine):
    """Fetch HTML and publish dom.loaded event"""

    async def discover(self, url: str):
        self.log.append('crawl.started', {'url': url, 'engine': 'beautifulsoup'})

        # Fetch HTML
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                html = await response.text()

        # Publish DOM loaded event
        self.log.append('dom.loaded', {
            'url': url,
            'html': html,
            'html_length': len(html)
        })

        self.log.append('crawl.completed', {'url': url})

class PlaywrightEngine(DiscoveryEngine):
    """Browser automation + network interception"""

    async def discover(self, url: str):
        self.log.append('crawl.started', {'url': url, 'engine': 'playwright'})

        page = await self.browser.new_page()

        # Capture network traffic
        page.on('request', lambda req: self.log.append('network.requested', {
            'url': req.url, 'method': req.method
        }))

        # Navigate and wait
        await page.goto(url)
        await page.wait_for_load_state('networkidle')

        # Publish DOM loaded
        html = await page.content()
        self.log.append('dom.loaded', {'url': url, 'html': html})

        self.log.append('crawl.completed', {'url': url})
        await page.close()
```

### Layer 3: Content Inspection

Content inspectors analyze fetched content and publish discovery events. Inspectors subscribe to engine events (like `dom.loaded`) and extract structured information such as links, embedded data, and API endpoints. Multiple inspectors can run concurrently, each specializing in different content types.

#### HTMLURLInspector

Extracts links from HTML elements including `<a href="">`, `<script src="">`, and `<link href="">` tags.

**Features**:
- Extract hyperlinks from `<a>` tags
- Parse script and asset URLs
- Handle relative vs absolute URLs
- Sources: `html_a_tag`, `html_script`

**Example Implementation:**
```python
class HTMLURLInspector:
    """Subscribes to dom.loaded, publishes url.discovered events"""

    def __init__(self, event_log: EventLog):
        self.log = event_log
        self.log.subscribe('dom.loaded', self.on_dom_loaded)

    def on_dom_loaded(self, event: Event):
        """Extract links from HTML"""
        html = event.data['html']
        url = event.data['url']
        soup = BeautifulSoup(html, 'lxml')

        for link in soup.find_all('a', href=True):
            self.log.append('url.discovered', {
                'url': urljoin(url, link['href']),
                'source': 'html_a_tag',
                'discovered_from': url
            })
```

#### NextDataInspector

Extracts `__NEXT_DATA__` from Next.js pages and recursively walks the JSON structure to find embedded API URLs.

**Features**:
- Extract Next.js inline data from `<script id="__NEXT_DATA__">`
- Recursively walk JSON to find API endpoints
- NBA.com-specific: Page props often contain API endpoints
- Source: `next_data`

**Example Implementation:**
```python
class NextDataInspector:
    """Subscribes to dom.loaded, extracts __NEXT_DATA__"""

    def __init__(self, event_log: EventLog):
        self.log = event_log
        self.log.subscribe('dom.loaded', self.on_dom_loaded)

    def on_dom_loaded(self, event: Event):
        html = event.data['html']
        url = event.data['url']

        soup = BeautifulSoup(html, 'lxml')
        next_data_tag = soup.find('script', id='__NEXT_DATA__')

        if next_data_tag:
            data = json.loads(next_data_tag.string)
            self.log.append('next_data.discovered', {'url': url, 'data': data})

            # Extract URLs from JSON and publish url.discovered
            for url_found in self.extract_urls_from_json(data):
                self.log.append('url.discovered', {
                    'url': url_found,
                    'source': 'next_data',
                    'discovered_from': url
                })
```

#### JavaScriptInspector

Extracts API endpoints from JavaScript code using pattern matching.

**Features**:
- Extract API endpoints from JavaScript code
- Regex patterns for `fetch()`, `axios.get()`, API config objects
- Parse inline API calls in `<script>` tags
- Source: `javascript_code`

**Example Implementation:**
```python
class JavaScriptInspector:
    """Subscribes to dom.loaded, extracts API endpoints from JavaScript"""

    def __init__(self, event_log: EventLog):
        self.log = event_log
        self.log.subscribe('dom.loaded', self.on_dom_loaded)

    def on_dom_loaded(self, event: Event):
        html = event.data['html']
        url = event.data['url']

        soup = BeautifulSoup(html, 'lxml')

        # Find all script tags
        for script in soup.find_all('script'):
            if script.string:
                # Pattern match for fetch(), axios, API calls
                endpoints = self.extract_api_patterns(script.string)

                for endpoint in endpoints:
                    self.log.append('url.discovered', {
                        'url': endpoint,
                        'source': 'javascript_code',
                        'discovered_from': url
                    })

    def extract_api_patterns(self, js_code: str) -> List[str]:
        """Extract API endpoints from JavaScript code"""
        # ... regex patterns for fetch(), axios, etc.
```

### Layer 4: URL Filter & Deduplication

URL filtering determines which discovered links should be crawled and which should be skipped based on configurable rules and pattern detection.

**Purpose**: Prevent crawling duplicate patterns and unwanted content

**The Problem**: NBA.com has patterns like `/teams/{team_id}/players/{player_id}` that would generate 13,500+ URLs with identical structure. The filter identifies ONE representative URL per pattern.

**Responsibilities**:
- Subscribe to `url.discovered` events
- Apply domain allowlist (nba.com, cdn.nba.com, etc.)
- Apply user-defined allowlist/blocklist regex patterns
- Filter static assets (images, CSS, JS)
- Detect URL patterns and skip duplicates
- Publish `url.accepted` or `url.filtered` events

**Key Components**:
- `URLProcessor` - Event consumer that applies filtering and deduplication rules
- `URLNormalizer` - Convert URLs to patterns (e.g., `/teams/{id}`)
- `PatternMatcher` - Detect if URL matches existing pattern
- `VisitedTracker` - Track crawled URLs and patterns

**Example Pattern Detection**:
```
Discovered:
  /teams/1610612737/stats → ACCEPT (first of pattern)
  /teams/1610612738/stats → SKIP (matches /teams/{id}/stats)
  /teams/1610612739/stats → SKIP (matches /teams/{id}/stats)
```

**Example Implementation**:

```python
class URLProcessor:
    """Subscribes to url.discovered, publishes url.accepted, url.rejected, or url.duplicate"""

    def __init__(self, event_log: EventLog, config_path: str):
        self.log = event_log
        self.config_path = config_path
        self.patterns_seen: Dict[str, str] = {}  # pattern -> example_url

        # Subscribe to link discovery events
        self.log.subscribe('url.discovered', self.on_link_discovered)

    def on_link_discovered(self, event: Event):
        """Filter discovered URLs"""
        url = event.data['url']

        # Apply domain allowlist
        if not self.is_allowed_domain(url):
            self.log.append('url.filtered', {
                'url': url,
                'reason': 'blocked_domain'
            })
            return

        # Filter static assets
        if self.is_static_asset(url):
            self.log.append('url.filtered', {
                'url': url,
                'reason': 'static_asset'
            })
            return

        # Pattern detection
        pattern = self.normalize_to_pattern(url)
        if pattern in self.patterns_seen:
            self.log.append('url.filtered', {
                'url': url,
                'reason': 'pattern_duplicate',
                'pattern': pattern,
                'example_url': self.patterns_seen[pattern]
            })
            return

        # Accept URL
        self.patterns_seen[pattern] = url
        self.log.append('url.accepted', {
            'url': url,
            'pattern': pattern
        })

    def normalize_to_pattern(self, url: str) -> str:
        """Convert /teams/1610612737/stats -> /teams/{id}/stats"""
        # Replace numeric IDs with {id} placeholder
        import re
        return re.sub(r'/\d+', '/{id}', url)

    def is_allowed_domain(self, url: str) -> bool:
        """Check if URL domain is in allowlist"""
        # ... domain validation logic

    def is_static_asset(self, url: str) -> bool:
        """Check if URL is a static asset (image, CSS, JS)"""
        # ... static asset detection logic
```

### Layer 5: Catalog (Discovery Index)

The Catalog is an event consumer that subscribes to discovery events and builds a structured index of what Scout has discovered - URLs, embedded data sources, and API endpoints.

**Purpose**: Store and organize discovered URLs with response metadata for human review and library development

**Responsibilities**:
- Subscribe to `url.discovered` and `network.responded` events
- Build catalog entries with URL patterns, response metadata, and schemas
- Track relationships between pages (discovered_from)
- Export catalog to JSON/CSV for analysis
- Categorize endpoints by type (stats, players, schedules, etc.)

**Key Components**:
- `Catalog` - Event consumer that builds catalog from events
- `ResponseAnalyzer` - Analyze response content-type and infer schemas
- `SchemaInferrer` - Generate JSON schemas from response samples

**Event Flow**:
```
url.discovered → Catalog adds entry
network.responded → Catalog enriches with response metadata
pattern.detected → Catalog updates entry with pattern info
```

**Example Implementation**:

```python
@dataclass
class CatalogEntry:
    url: str
    source: str  # html_a_tag, next_data, javascript_code
    discovered_from: str
    pattern: Optional[str] = None
    content_type: Optional[str] = None
    status_code: Optional[int] = None
    schema: Optional[dict] = None

class Catalog:
    """Subscribes to discovery events, builds structured index"""

    def __init__(self, event_log: EventLog):
        self.log = event_log
        self.entries: List[CatalogEntry] = []
        self.url_to_entry: Dict[str, CatalogEntry] = {}

        # Subscribe to relevant events
        self.log.subscribe('url.discovered', self.on_link_discovered)
        self.log.subscribe('network.responded', self.on_network_responded)
        self.log.subscribe('url.accepted', self.on_url_accepted)

    def on_link_discovered(self, event: Event):
        """Add new catalog entry"""
        url = event.data['url']
        entry = CatalogEntry(
            url=url,
            source=event.data['source'],
            discovered_from=event.data['discovered_from']
        )
        self.entries.append(entry)
        self.url_to_entry[url] = entry

    def on_network_responded(self, event: Event):
        """Enrich with response metadata"""
        url = event.data['url']
        if url in self.url_to_entry:
            entry = self.url_to_entry[url]
            entry.content_type = event.data.get('content_type')
            entry.status_code = event.data.get('status')

    def on_url_accepted(self, event: Event):
        """Update with pattern info"""
        url = event.data['url']
        if url in self.url_to_entry:
            self.url_to_entry[url].pattern = event.data.get('pattern')

    def export_json(self, filepath: str):
        """Export catalog to JSON"""
        with open(filepath, 'w') as f:
            json.dump([asdict(e) for e in self.entries], f, indent=2)
```

### Layer 6: Execution

Execution manages how the discovery process runs, coordinating all components and managing the crawling workflow. This layer wires components together via the EventLog and orchestrates multi-level crawling with depth limits and queue management.

#### Orchestration (Scout)

Scout initializes, coordinates, and wires all components together via the EventLog to provide simple API for discovery

**Responsibilities**:
- Initialize EventLog as central pub/sub
- Wire engines, inspectors, filters, catalog together
- Provide simple `discover()` API
- Export catalog and event log
- Handle configuration

**Example Implementation**:

```python
class Scout:
    def __init__(self, config: ScoutConfig):
        # Create event infrastructure
        self.log = InMemoryEventLog()  # or FileEventLog("events.jsonl")

        # Initialize engine
        self.engine = PlaywrightEngine(event_log=self.log)

        # Initialize inspectors as consumers
        self.html_inspector = HTMLURLInspector(self.log)
        self.nextdata_inspector = NextDataInspector(self.log)

        # Initialize other consumers
        self.catalog = Catalog(self.log)
        self.url_processor = URLProcessor(self.log, config_path)

    async def discover(self, seed_urls: List[str]):
        """Start discovery"""
        for url in seed_urls:
            await self.engine.discover(url)
            # Event log automatically notifies all subscribers

    def export_catalog(self):
        """Export catalog built from events"""
        return self.catalog.entries

    def export_events(self, filepath: str):
        """Export event log for debugging"""
        with open(filepath, 'w') as f:
            for event in self.log.replay():
                event_dict = {
                    "timestamp": event.timestamp.isoformat(),
                    "event_type": event.event_type,
                    "data": event.data,
                }
                f.write(json.dumps(event_dict) + "\n")
```

#### Crawl Queue Management

Crawl Queue Management coordinates the overall crawling process, managing which URLs to visit and respecting depth limits.

**Responsibilities**:
- Manage queue of URLs to crawl
- Subscribe to `url.accepted` events to add URLs to queue
- Respect `max_depth` configuration
- Trigger engine discovery for queued URLs
- Track crawl progress (visited, queued, depth)
- Handle graceful shutdown and resumption

**Key Components**:
- `CrawlQueue` - Priority queue of URLs to visit
- `DepthTracker` - Track URL depth from seed URLs
- Event subscribers for workflow coordination

**Example Implementation**:

```python
class CrawlQueue:
    """Manages URL queue and depth tracking"""

    def __init__(self, event_log: EventLog, max_depth: int = 2):
        self.log = event_log
        self.max_depth = max_depth
        self.queue: List[Tuple[str, int]] = []  # (url, depth)
        self.visited: Set[str] = set()

        # Subscribe to url.accepted events
        self.log.subscribe('url.accepted', self.on_url_accepted)

    def on_url_accepted(self, event: Event):
        """Add accepted URL to queue if within depth limit"""
        url = event.data['url']
        discovered_from = event.data.get('discovered_from')

        # Calculate depth
        depth = self.get_depth(discovered_from) + 1

        if depth <= self.max_depth and url not in self.visited:
            self.queue.append((url, depth))
            self.visited.add(url)

    def get_depth(self, url: Optional[str]) -> int:
        """Calculate depth of URL from seed URLs"""
        # ... depth calculation logic
        return 0  # seed URLs have depth 0

    async def process_queue(self, engine: DiscoveryEngine):
        """Process URLs from queue"""
        while self.queue:
            url, depth = self.queue.pop(0)
            await engine.discover(url)
```

#### Rate Limiting

Rate limiting ensures the crawler doesn't overwhelm target servers and respects web crawling etiquette.

**Responsibilities**:
- Throttle requests with configurable delays
- Limit concurrent requests
- Implement backoff on errors
- Optional robots.txt compliance
- Track request timing and throttling

**Key Components**:
- `RateLimiter` - Request throttling implementation
- Configurable delay settings (delay_seconds, max_concurrent)
- Exponential backoff on failures

**Example Implementation**:

```python
import asyncio
from datetime import datetime
from typing import Optional

class RateLimiter:
    """Throttle requests to respect target servers"""

    def __init__(self, delay_seconds: float = 1.0, max_concurrent: int = 5):
        self.delay = delay_seconds
        self.max_concurrent = max_concurrent
        self.last_request: Optional[datetime] = None
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def acquire(self):
        """Wait before allowing next request"""
        async with self.semaphore:
            if self.last_request:
                elapsed = (datetime.now() - self.last_request).total_seconds()
                if elapsed < self.delay:
                    await asyncio.sleep(self.delay - elapsed)
            self.last_request = datetime.now()

    async def with_backoff(self, coro, max_retries: int = 3):
        """Execute with exponential backoff on errors"""
        for attempt in range(max_retries):
            try:
                await self.acquire()
                return await coro
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                wait_time = 2 ** attempt  # Exponential backoff
                await asyncio.sleep(wait_time)
```

### Layer 7: Observability

Observability provides visibility into the crawling process through the **EventLog** and additional monitoring tools. The immutable event log serves as the primary observability mechanism, capturing complete system behavior. Additional components build on this foundation to provide real-time monitoring, metrics aggregation, and debugging capabilities.

#### Progress Monitoring

Progress monitoring builds on the event log to provide real-time visibility into crawling status.

**Responsibilities**:
- Subscribe to events and aggregate metrics
- Track URLs discovered, crawled, filtered, errors
- Calculate completion percentage and crawl rate
- Provide progress callbacks for UI integration
- Optional verbose logging modes

**Example Implementation**:

```python
class ProgressMonitor:
    """Real-time progress monitoring via event subscription"""

    def __init__(self, event_log: EventLog):
        self.stats = {
            'discovered': 0,
            'crawled': 0,
            'filtered': 0,
            'errors': 0
        }

        # Subscribe to key events
        event_log.subscribe('url.discovered', lambda e: self.increment('discovered'))
        event_log.subscribe('crawl.completed', lambda e: self.increment('crawled'))
        event_log.subscribe('url.filtered', lambda e: self.increment('filtered'))
        event_log.subscribe('crawl.failed', lambda e: self.increment('errors'))

    def increment(self, key: str):
        self.stats[key] += 1
        self.report_progress()

    def report_progress(self):
        """Report current progress"""
        print(f"📊 Progress: {self.stats['crawled']} crawled | "
              f"{self.stats['discovered']} discovered | "
              f"{self.stats['filtered']} filtered | "
              f"{self.stats['errors']} errors")

# Usage
monitor = ProgressMonitor(event_log)
await scout.discover(['https://nba.com'])

# Output (real-time):
# 📊 Progress: 1 crawled | 47 discovered | 12 filtered | 0 errors
# 📊 Progress: 2 crawled | 89 discovered | 23 filtered | 0 errors
```

#### Event Log Analysis

The EventLog (Layer 1) is the **primary observability mechanism**. Every action is recorded as an immutable event, providing complete system history.

**Observability Capabilities**:
- **Replay events** for debugging (`event_log.replay(['crawl.failed'])`)
- **Export complete history** to JSONL for analysis
- **Filter events** by type to understand specific behaviors
- **Trace URL discovery** by following `discovered_from` relationships
- **Identify bottlenecks** by analyzing event timing patterns

**Example: Debugging Failed Crawls**:

```python
# Replay all failures to understand what went wrong
for event in event_log.replay(['crawl.failed', 'next_data.parse_failed']):
    print(f"{event.timestamp} | {event.event_type} | {event.data}")

# Output:
# 2025-10-01 10:05:23 | crawl.failed | {'url': 'nba.com/stats', 'error': 'TimeoutError'}
# 2025-10-01 10:06:15 | next_data.parse_failed | {'url': 'nba.com/players', 'error': 'Invalid JSON'}
```

#### Discovery Index Export

The Discovery Index (Layer 5) provides a **structured, human-readable view** of what Scout has discovered. While the EventLog captures raw facts, the Discovery Index organizes them for analysis and library development.

**Export Formats**:
- **JSON** - Structured endpoint catalog with metadata
- **CSV** - Tabular format for spreadsheet analysis
- **Markdown** - Human-readable documentation

**Example: Export & Analyze Discoveries**:

```python
# Export discovery index for human review
discoveries = scout.export_catalog()

# Analyze what Scout discovered
print(f"📁 Total discoveries: {len(discoveries)}")

# Group by content type
by_type = {}
for item in discoveries:
    content_type = item.get('content_type', 'unknown')
    by_type[content_type] = by_type.get(content_type, 0) + 1

print("📊 Discoveries by content type:")
for content_type, count in by_type.items():
    print(f"  {content_type}: {count}")

# Output:
# 📁 Total discoveries: 47
# 📊 Discoveries by content type:
#   application/json: 23
#   text/html: 18 (includes Next.js pages with __NEXT_DATA__)
#   text/javascript: 6
```

**Key Components**:
- Event log replay and filtering (Layer 1)
- Discovery Index export and analysis (Layer 5)
- Real-time event subscribers for metrics
- Progress aggregation and reporting
- Python `logging` integration for detailed traces
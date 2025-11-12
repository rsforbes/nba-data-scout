"""Scout orchestrator - wires all components together."""

import importlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from nba_data_scout.config import ScoutConfig
from nba_data_scout.event_log.event_log import EventLog
from nba_data_scout.filtering.url_classifier import URLClassifier
from nba_data_scout.filtering.url_processor import URLProcessor
from nba_data_scout.storage.blob_store import BlobStore


@dataclass
class CrawlState:
    """Manages link following state during crawl."""

    url_depths: dict[str, int] = field(default_factory=dict)
    crawl_queue: list[str] = field(default_factory=list)
    queued_urls: set[str] = field(default_factory=set)


class Scout:
    """Orchestrates web crawling and discovery.

    Scout wires together all components (engine, inspectors, classifier)
    and provides a simple API for discovering data sources.

    Example:
        scout = Scout(seed_urls=["https://www.nba.com"])
        await scout.discover()
        scout.close()
    """

    def __init__(  # pylint: disable=too-many-positional-arguments
        self,
        seed_urls: List[str],
        config: Optional[ScoutConfig] = None,
        config_path: Optional[str] = None,
        env_path: Optional[str] = None,
        event_log: Optional[EventLog] = None,
        blob_store: Optional[BlobStore] = None,
    ) -> None:
        """Initialize Scout.

        Args:
            seed_urls: Starting URLs to crawl
            config: Optional configuration instance. Takes precedence over file paths.
            config_path: Path to YAML config file. Defaults to config/scout_config.yaml
            env_path: Path to .env file. Defaults to .env
            event_log: Optional EventLog instance for dependency injection (testing).
            blob_store: Optional BlobStore instance for dependency injection (testing).

        Note:
            Priority: config > config_path/env_path > defaults from YAML
            If config is provided, config_path and env_path are ignored.
            If config_path or env_path are provided, loads from files.
            Otherwise, loads from default config/scout_config.yaml.

            Dependencies (event_log, blob_store) use or-pattern:
            Injected instances take precedence, otherwise creates from config.
        """
        self.seed_urls = seed_urls

        # Configuration: config arg > from_file(paths) > from_file(defaults)
        self.config = (
            config
            or (
                ScoutConfig.from_file(config_path=config_path, env_path=env_path)
                if config_path or env_path
                else None
            )
            or ScoutConfig.from_file()
        )

        # Ensure registry is loaded
        if not self.config.registry:
            default_config = ScoutConfig.from_file()
            self.config.registry = default_config.registry

        # Dependencies: injected instances or create from config
        self.event_log = event_log or self._create_event_log()
        self.blob_store = blob_store or self._create_blob_store()

        # Dynamically create discovery engine from registry
        engine_class = self._load_component("engines", self.config.engine)
        self.engine = engine_class(self.event_log, self.blob_store)

        # Dynamically create inspectors from registry
        self.inspectors = [
            self._load_component("inspectors", name)(self.event_log, self.blob_store)
            for name in self.config.inspectors
        ]

        # Optionally create URL processor (deduplication + filtering)
        self.url_processor = None
        if self.config.enable_processor:
            self.url_processor = URLProcessor(
                self.event_log, self.config.processor_config
            )

        # Optionally create URL classifier
        self.url_classifier = None
        if self.config.enable_classifier:
            self.url_classifier = URLClassifier(self.event_log)

        # Link following state
        self.crawl_state = CrawlState()

    def _create_event_log(self) -> EventLog:
        """Create FileEventLog from config paths.

        Returns:
            FileEventLog instance
        """
        from nba_data_scout.event_log.file_event_log import FileEventLog

        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        log_path = output_dir / self.config.event_log_path
        return FileEventLog(str(log_path))

    def _create_blob_store(self) -> BlobStore:
        """Create BlobStore from config paths.

        Returns:
            BlobStore instance
        """
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        blob_path = output_dir / self.config.blob_store_path
        return BlobStore(str(blob_path))

    def _load_component(self, category: str, name: str):
        """Dynamically load a component class from the registry.

        Args:
            category: Component category ("engines" or "inspectors")
            name: Component name (e.g., "playwright", "html_link")

        Returns:
            Component class

        Raises:
            ValueError: If component not found in registry
            ImportError: If module cannot be imported
        """
        # Get module.Class from registry
        if category not in self.config.registry:
            raise ValueError(f"Category '{category}' not found in registry")

        if name not in self.config.registry[category]:
            raise ValueError(
                f"Component '{name}' not found in registry category '{category}'"
            )

        module_class = self.config.registry[category][name]

        # Parse module.Class
        if "." not in module_class:
            raise ValueError(
                f"Invalid registry format: '{module_class}' (expected 'module.Class')"
            )

        module_name, class_name = module_class.rsplit(".", 1)

        # Build full module path based on category
        if category == "engines":
            full_module = f"nba_data_scout.discovery.{module_name}"
        elif category == "inspectors":
            full_module = f"nba_data_scout.inspection.{module_name}"
        else:
            raise ValueError(f"Unknown category: {category}")

        # Import and return class
        module = importlib.import_module(full_module)
        return getattr(module, class_name)

    def _on_url_discovered(self, event) -> None:
        """Handle url.discovered or url.accepted events.

        Calculates depth and adds URLs to crawl queue if within max_depth.

        Args:
            event: url.discovered or url.accepted event
        """
        url = event.data["url"]
        discovered_from = event.data.get("discovered_from", "")

        # Skip if already queued
        if url in self.crawl_state.queued_urls:
            return

        # Calculate depth from parent
        parent_depth = self.crawl_state.url_depths.get(discovered_from, 0)
        child_depth = parent_depth + 1

        # Only queue if within max_depth
        if child_depth <= self.config.max_depth:
            self.crawl_state.url_depths[url] = child_depth
            self.crawl_state.crawl_queue.append(url)
            self.crawl_state.queued_urls.add(url)

    async def discover(self) -> None:
        """Discover data sources from seed URLs.

        Crawls seed URLs and optionally follows links based on config.
        Respects rate_limit_delay and max_concurrent_requests.
        """
        import asyncio

        # Create semaphore for concurrent request limiting
        semaphore = asyncio.Semaphore(self.config.max_concurrent_requests)

        async def _crawl_with_semaphore(url: str, delay: float = 0) -> None:
            """Crawl a URL with semaphore and rate limiting.

            Args:
                url: URL to crawl
                delay: Delay in seconds before starting request
            """
            if delay > 0:
                await asyncio.sleep(delay)
            async with semaphore:
                await self.engine.discover(url)

        # Initialize seed URLs at depth 0
        for url in self.seed_urls:
            self.crawl_state.url_depths[url] = 0
            self.crawl_state.queued_urls.add(url)  # Mark as queued

        # Start URL processor (if enabled)
        if self.url_processor:
            self.url_processor.start()

        # Subscribe to url events if following links
        if self.config.follow_links:
            # If URLProcessor is enabled, subscribe to url.accepted (filtered URLs)
            # If URLProcessor is disabled, subscribe to url.discovered (all URLs)
            event_type = "url.accepted" if self.url_processor else "url.discovered"
            self.event_log.subscribe(event_type, self._on_url_discovered)

        await self.engine.start()

        try:
            # Crawl seed URLs concurrently
            seed_tasks = []
            for i, url in enumerate(self.seed_urls):
                # Add delay before each request (except first)
                delay = self.config.rate_limit_delay if i > 0 else 0
                task = asyncio.create_task(_crawl_with_semaphore(url, delay * i))
                seed_tasks.append(task)

            await asyncio.gather(*seed_tasks)

            # Follow links concurrently (if enabled)
            if self.config.follow_links:
                tasks = set()
                request_count = len(
                    self.seed_urls
                )  # Track total requests for rate limiting

                while self.crawl_state.crawl_queue or tasks:
                    # Spawn tasks for all queued URLs
                    while self.crawl_state.crawl_queue:
                        url = self.crawl_state.crawl_queue.pop(0)
                        # Add delay based on request count
                        delay = self.config.rate_limit_delay if request_count > 0 else 0
                        task = asyncio.create_task(
                            _crawl_with_semaphore(url, delay * request_count)
                        )
                        tasks.add(task)
                        request_count += 1

                    # Wait for at least one task to complete (or all if queue is empty)
                    if tasks:
                        _, tasks = await asyncio.wait(
                            tasks, return_when=asyncio.FIRST_COMPLETED
                        )

        finally:
            await self.engine.stop()

    def close(self) -> None:
        """Close event log and cleanup resources."""
        self.event_log.close()

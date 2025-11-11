"""Scout orchestrator - wires all components together."""

import importlib
from pathlib import Path
from typing import List, Optional

from nba_data_scout.config import ScoutConfig
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.filtering.url_classifier import URLClassifier
from nba_data_scout.filtering.url_processor import URLProcessor
from nba_data_scout.storage.blob_store import BlobStore


class Scout:
    """Orchestrates web crawling and discovery.

    Scout wires together all components (engine, inspectors, classifier)
    and provides a simple API for discovering data sources.

    Example:
        scout = Scout(seed_urls=["https://www.nba.com"])
        await scout.discover()
        scout.close()
    """

    def __init__(
        self,
        seed_urls: List[str],
        config: Optional[ScoutConfig] = None,
        config_path: Optional[str] = None,
        env_path: Optional[str] = None,
    ) -> None:
        """Initialize Scout.

        Args:
            seed_urls: Starting URLs to crawl
            config: Optional configuration instance. Takes precedence over file paths.
            config_path: Path to YAML config file. Defaults to config/scout_config.yaml
            env_path: Path to .env file. Defaults to .env

        Note:
            Priority: config > config_path/env_path > defaults
            If config is provided, config_path and env_path are ignored.
            If config_path or env_path are provided, loads from files.
            Otherwise, attempts to load from default paths.
        """
        self.seed_urls = seed_urls

        # Determine configuration source
        if config is not None:
            # Direct config instance (highest priority)
            self.config = config
            # If no registry, load from default config file
            if not self.config.registry:
                default_config = ScoutConfig.from_file()
                self.config.registry = default_config.registry
        elif config_path is not None or env_path is not None:
            # Load from specified file paths
            self.config = ScoutConfig.from_file(
                config_path=config_path, env_path=env_path
            )
        else:
            # Try default file paths, fallback to defaults
            self.config = ScoutConfig.from_file()

        # Create output directory
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Create event log and blob store using configurable paths
        log_path = output_dir / self.config.event_log_path
        blob_path = output_dir / self.config.blob_store_path

        self.event_log = FileEventLog(str(log_path))
        self.blob_store = BlobStore(str(blob_path))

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

    async def discover(self) -> None:
        """Discover data sources from seed URLs.

        Crawls seed URLs and optionally follows links based on config.
        """
        # Start URL processor (if enabled)
        if self.url_processor:
            self.url_processor.start()

        await self.engine.start()

        try:
            # Crawl seed URLs
            for url in self.seed_urls:
                await self.engine.discover(url)

            # TODO: Implement link following based on config.follow_links and max_depth
            # For now, just crawl seed URLs (max_depth=0)

        finally:
            await self.engine.stop()

    def close(self) -> None:
        """Close event log and cleanup resources."""
        self.event_log.close()

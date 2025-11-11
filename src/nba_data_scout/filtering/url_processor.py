"""URL processing - combined deduplication and filtering.

URLProcessor is the single owner of URL acceptance decisions, coordinating
both deduplication and filtering to publish final url.accepted events.
"""

from pathlib import Path
from typing import Optional

import yaml

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog


class URLProcessor:
    """
    Single owner of URL acceptance decision pipeline.

    Coordinates deduplication + filtering to determine which URLs should
    be crawled. Subscribes to url.discovered and publishes:
    - url.duplicate: URLs seen before (efficient early exit)
    - url.rejected: URLs matching rejection patterns (with reason)
    - url.accepted: URLs that pass both checks (ready to crawl)

    Processing order:
    1. Deduplication check (fail fast on duplicates)
    2. Filter check (only for unique URLs)
    3. Publish url.accepted (only unique, filtered URLs)
    """

    def __init__(self, event_log: EventLog, config_path: str):
        """
        Initialize URLProcessor with event log and configuration.

        Args:
            event_log: Event log for pub/sub
            config_path: Path to YAML configuration file with rejection patterns

        Raises:
            FileNotFoundError: If config file doesn't exist
        """
        self.event_log = event_log
        self.config_path = Path(config_path)
        self.seen_urls: set[str] = set()
        self.reject_patterns = self._load_config()

    def _load_config(self) -> list[dict[str, str]]:
        """Load filter configuration from YAML file.

        Returns:
            List of rejection patterns with pattern and reason

        Raises:
            FileNotFoundError: If config file doesn't exist
        """
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, encoding="utf-8") as f:
            config = yaml.safe_load(f)

        return config.get("reject_patterns", [])

    def _should_reject(self, url: str) -> Optional[dict[str, str]]:
        """
        Check if URL matches any rejection pattern.

        Args:
            url: URL to check

        Returns:
            Dict with pattern and reason if rejected, None otherwise
        """
        url_lower = url.lower()

        for rule in self.reject_patterns:
            pattern = rule["pattern"].lower()
            if pattern in url_lower:
                return {"pattern": rule["pattern"], "reason": rule["reason"]}

        return None

    def _process_url(self, event: Event) -> None:
        """
        Process url.discovered event through dedupe + filter pipeline.

        Args:
            event: url.discovered event
        """
        url = event.data["url"]

        # Step 1: Deduplication check (fail fast)
        if url in self.seen_urls:
            self.event_log.append(
                event_type="url.duplicate",
                data={
                    "url": url,
                    "discovered_from": event.data.get("discovered_from", "unknown"),
                },
            )
            return  # Stop here - duplicate

        # Step 2: Filter check (only for unique URLs)
        rejection = self._should_reject(url)
        if rejection:
            # Rejected - do NOT track in seen_urls
            self.event_log.append(
                event_type="url.rejected",
                data={
                    "url": url,
                    "reason": rejection["reason"],
                    "pattern": rejection["pattern"],
                },
            )
            return  # Stop here - rejected

        # Step 3: Accepted - track and publish
        self.seen_urls.add(url)
        self.event_log.append(
            event_type="url.accepted",
            data=event.data,  # Preserve all original data
        )

    def start(self) -> None:
        """Start subscribing to url.discovered events."""
        self.event_log.subscribe("url.discovered", self._process_url)

    def stop(self) -> None:
        """Stop subscribing to events."""
        # Note: Current EventLog ABC doesn't provide unsubscribe
        # For now, we don't remove the handler
        # This is a known limitation that should be addressed in EventLog

"""URL filtering to reject unwanted URLs."""

from pathlib import Path
from typing import Optional

import yaml

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog


class URLFilter:
    """
    Filters URLs based on configured rejection patterns.

    Subscribes to url.discovered events and publishes:
    - url.rejected: URLs matching rejection patterns (with reason)
    - url.accepted: URLs that pass all filters
    """

    def __init__(self, event_log: EventLog, config_path: str):
        """
        Initialize URLFilter with event log and configuration.

        Args:
            event_log: Event log for pub/sub
            config_path: Path to YAML configuration file

        Raises:
            FileNotFoundError: If config file doesn't exist
        """
        self.event_log = event_log
        self.config_path = Path(config_path)
        self.reject_patterns = self._load_config()

    def _load_config(self) -> list[dict[str, str]]:
        """Load filter configuration from YAML file."""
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

    def _handle_url_discovered(self, event: Event) -> None:
        """Handle url.discovered events and filter URLs."""
        url = event.data["url"]
        rejection = self._should_reject(url)

        if rejection:
            # Append url.rejected with reason and pattern
            self.event_log.append(
                event_type="url.rejected",
                data={
                    "url": url,
                    "reason": rejection["reason"],
                    "pattern": rejection["pattern"],
                },
            )
        else:
            # Append url.accepted with original data
            self.event_log.append(
                event_type="url.accepted",
                data=event.data,
            )

    def start(self) -> None:
        """Start subscribing to url.discovered events."""
        self.event_log.subscribe("url.discovered", self._handle_url_discovered)

    def stop(self) -> None:
        """Stop subscribing to events."""
        # Note: Current EventLog ABC doesn't provide unsubscribe
        # For now, we don't remove the handler
        # This is a known limitation that should be addressed in EventLog

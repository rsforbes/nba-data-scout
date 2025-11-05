"""URL classifier for categorizing discovered links.

Classifies URLs into categories (API, CDN, etc.) based on external
configuration file. Classification rules are loaded from YAML config
to allow tuning without code changes.
"""

import re
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import yaml

from nba_data_scout.event_log.event_log import EventLog


class URLClassifier:
    """Classifies URLs into categories based on configuration.

    Subscribes to link.discovered events and publishes categorized events:
    - api.discovered: API endpoints
    - cdn.discovered: CDN/static content

    Configuration loaded from YAML file defines:
    - domains: Exact domain matches
    - patterns: Regex patterns for precise URL matching
    - extensions: File extension matches
    """

    def __init__(self, event_log: EventLog, config_path: Optional[str] = None) -> None:
        """Initialize URLClassifier.

        Args:
            event_log: Event log for pub/sub
            config_path: Optional path to config file. Defaults to package config.
        """
        self.log = event_log
        self.config = self._load_config(config_path)
        self.compiled_patterns = self._compile_patterns()

        # Subscribe to link.discovered events
        self.log.subscribe("link.discovered", self._on_link_discovered)

    def _load_config(self, config_path: Optional[str] = None) -> dict:
        """Load classification rules from YAML config.

        Args:
            config_path: Optional path to config file

        Returns:
            Configuration dictionary
        """
        if config_path:
            path = Path(config_path)
        else:
            # Default to package config
            package_root = Path(__file__).parent.parent.parent.parent
            path = package_root / "config" / "url_classification.yaml"

        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _compile_patterns(self) -> dict:
        """Compile regex patterns from config.

        Returns:
            Dictionary mapping category -> list of compiled regex patterns
        """
        compiled = {}

        for category in ["api", "cdn", "ignore"]:
            if category not in self.config:
                continue

            category_config = self.config[category]
            if "patterns" in category_config:
                compiled[category] = [
                    re.compile(pattern) for pattern in category_config["patterns"]
                ]

        return compiled

    def _on_link_discovered(self, event) -> None:
        """Handle link.discovered events.

        Args:
            event: link.discovered event
        """
        url = event.data["url"]
        source = event.data["source"]
        discovered_from = event.data["discovered_from"]

        # Check ignore rules first
        if self._should_ignore(url):
            return

        # Classify URL
        category = self._classify_url(url)
        if category:
            # Publish categorized event
            event_type = f"{category}.discovered"
            self.log.append(
                event_type,
                {
                    "url": url,
                    "category": category,
                    "source": source,
                    "discovered_from": discovered_from,
                },
            )

    def _should_ignore(self, url: str) -> bool:
        """Check if URL should be ignored.

        Args:
            url: URL to check

        Returns:
            True if URL should be ignored
        """
        if "ignore" not in self.config:
            return False

        ignore_config = self.config["ignore"]
        parsed = urlparse(url)

        # Check regex patterns first
        if "ignore" in self.compiled_patterns:
            for pattern in self.compiled_patterns["ignore"]:
                if pattern.search(url):
                    return True

        # Check domain
        if "domains" in ignore_config:
            domain = parsed.netloc.lower()
            for ignore_domain in ignore_config["domains"]:
                if domain == ignore_domain.lower() or domain.endswith(
                    f".{ignore_domain.lower()}"
                ):
                    return True

        return False

    def _classify_url(self, url: str) -> Optional[str]:
        """Classify URL into a category.

        Args:
            url: URL to classify

        Returns:
            Category name (api, cdn) or None
        """
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        path = parsed.path.lower()

        # Check each category
        for category in ["api", "cdn"]:
            if category not in self.config:
                continue

            # Check regex patterns first (most specific)
            if category in self.compiled_patterns:
                for pattern in self.compiled_patterns[category]:
                    if pattern.search(url):
                        return category

            category_config = self.config[category]

            # Check domain match
            if "domains" in category_config:
                for pattern_domain in category_config["domains"]:
                    if domain == pattern_domain.lower() or domain.endswith(
                        f".{pattern_domain.lower()}"
                    ):
                        return category

            # Check extension
            if "extensions" in category_config:
                for ext in category_config["extensions"]:
                    if path.endswith(ext.lower()):
                        return category

        return None

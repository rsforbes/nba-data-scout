"""JavaScript link inspector for extracting links from script tags."""

import re
from typing import Set
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from nba_data_scout.inspection.dom_inspector import DOMInspector


class JavascriptLinkInspector(DOMInspector):
    """Inspects JavaScript content and publishes link.discovered events.

    Subscribes to dom.loaded events and extracts URLs from:
    - fetch() calls
    - Absolute URLs (http://, https://)
    - Relative API paths (/api/, /v1/, etc.)
    - JSON endpoints (*.json)

    Deduplicates discovered URLs and resolves relative paths to absolute URLs.

    Publishes:
    - link.discovered: When a URL is discovered in JavaScript
    """

    # Regex patterns for different URL formats in JavaScript
    PATTERNS = [
        # fetch() calls: fetch('url') or fetch("url") or fetch(`url`)
        (r'fetch\s*\(\s*[\'"`]([^\'"`]+)[\'"`]', "js_fetch"),
        # Absolute URLs: https://... or http://...
        (r'["\']((https?://[^\s"\'<>]+))["\']', "js_absolute"),
        # Relative API paths: "/api/..." or "/v1/..." or "*.json"
        (
            r'["\'](((/api/|/v1/|/v2/|/v3/)[^\s"\'<>]+)|([^\s"\'<>]+\.json))["\']',
            "js_api_path",
        ),
    ]

    def inspect(self, soup: BeautifulSoup, url: str) -> None:
        """Inspect JavaScript for links and publish link.discovered events.

        Args:
            soup: BeautifulSoup parsed HTML
            url: URL of the page being inspected
        """
        discovered_urls: Set[str] = set()

        # Find all script tags
        script_tags = soup.find_all("script")

        for script_tag in script_tags:
            # Skip external scripts (src attribute) - we only inspect inline scripts
            if script_tag.get("src"):
                continue

            script_content = script_tag.string
            if not script_content:
                continue

            # Extract URLs using all patterns
            for pattern, source in self.PATTERNS:
                matches = re.finditer(pattern, script_content)
                for match in matches:
                    # Get the first capturing group (the URL)
                    api_url = match.group(1)

                    # Resolve relative URLs to absolute
                    absolute_url = self.resolve_url(api_url, url)

                    # Deduplicate
                    if absolute_url not in discovered_urls:
                        discovered_urls.add(absolute_url)

                        # Publish event
                        self.log.append(
                            "link.discovered",
                            {
                                "url": absolute_url,
                                "source": source,
                                "discovered_from": url,
                            },
                        )

    def resolve_url(self, api_url: str, base_url: str) -> str:
        """Resolve relative URL to absolute URL.

        Args:
            api_url: API URL (may be relative or absolute)
            base_url: Base URL for resolving relative paths

        Returns:
            Absolute URL
        """
        # If already absolute, return as-is
        parsed = urlparse(api_url)
        if parsed.scheme:  # Has http:// or https://
            return api_url

        # Resolve relative path
        return urljoin(base_url, api_url)

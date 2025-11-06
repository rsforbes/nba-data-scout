"""JavaScript link inspector for extracting links from script tags."""

import re
from typing import Set
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from nba_data_scout.inspection.dom_inspector import DOMInspector


class JavascriptLinkInspector(DOMInspector):
    """Inspects JavaScript content and publishes link.discovered events.

    Extracts ALL URLs from JavaScript code (inline or external .js files).
    Does NOT filter - URLClassifier determines which are APIs, CDN, etc.

    Subscribes to dom.loaded events and extracts URLs from:
    - fetch() calls
    - Absolute URLs (http://, https://)
    - Relative paths starting with /

    Skips:
    - External scripts (src="...") - only inspects inline scripts
    - __NEXT_DATA__ blocks (id="__NEXT_DATA__") - handled by NextDataInspector
    - JSON data blocks (type="application/json") - not executable JavaScript

    Deduplicates discovered URLs and resolves relative paths to absolute URLs.

    Publishes:
    - link.discovered: When ANY URL is discovered in JavaScript

    Note: External .js file inspection will be added when queue management
    is implemented.
    """

    # Regex patterns for different URL formats in JavaScript
    PATTERNS = [
        # fetch() calls: fetch('url') or fetch("url") or fetch(`url`)
        (r'fetch\s*\(\s*[\'"`]([^\'"`]+)[\'"`]', "js_fetch"),
        # Absolute URLs: https://... or http://...
        (r'["\']((https?://[^\s"\'<>]+))["\']', "js_absolute"),
        # Relative paths: Any path starting with / (not filtered for /api/)
        (r'["\'](/[^\s"\'<>]+)["\']', "js_path"),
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

            # Skip __NEXT_DATA__ blocks (handled by NextDataInspector)
            if (
                script_tag.get("id") == "__NEXT_DATA__"
                or script_tag.get("type") == "application/json"
            ):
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

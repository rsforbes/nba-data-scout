"""Playwright-based discovery engine for fetching web content."""

from typing import Any, Dict, List, Optional

from playwright.async_api import Request, async_playwright

from nba_data_scout.discovery.discovery_engine import DiscoveryEngine
from nba_data_scout.event_log.event_log import EventLog
from nba_data_scout.storage.blob_store import BlobStore


class PlaywrightEngine(DiscoveryEngine):
    """Discovery engine using Playwright for browser automation.

    Publishes events:
    - crawl.started: When starting to fetch a URL
    - network.requested: For each network request made during page load
    - dom.loaded: When HTML content is loaded
    - crawl.completed: When fetch completes successfully
    - crawl.failed: When fetch fails

    Large content (>4KB) is automatically stored in BlobStore if provided,
    with only a reference stored in the event log.
    """

    BLOB_THRESHOLD = 4096  # 4KB - store content larger than this in blob_store

    def __init__(self, event_log: EventLog, blob_store: Optional[BlobStore] = None):
        super().__init__(event_log)
        self.browser = None
        self._playwright = None
        self._page = None
        self._intercepted_requests: List[Dict[str, Any]] = []
        self.blob_store = blob_store

    async def start(self):
        """Start the Playwright browser."""
        self._playwright = await async_playwright().start()
        self.browser = await self._playwright.chromium.launch(headless=True)
        self._page = await self.browser.new_page()

        # Set up request interception
        self._page.on("request", self._handle_request)

    async def stop(self):
        """Stop the Playwright browser."""
        if self._page:
            await self._page.close()
        if self.browser:
            await self.browser.close()
        if self._playwright:
            await self._playwright.stop()

    async def discover(self, url: str) -> None:
        """Fetch content from URL and publish events to event log."""
        self.log.append("crawl.started", {"url": url, "engine": "playwright"})

        try:
            # Clear previous requests
            self._intercepted_requests = []

            # Navigate and load page
            await self._page.goto(url)
            html = await self._page.content()

            # Prepare DOM loaded event data
            html_size = len(html.encode("utf-8"))
            event_data: Dict[str, Any] = {
                "url": url,
                "html_length": html_size,
            }

            # Store large HTML in blob_store if available
            if self.blob_store and html_size > self.BLOB_THRESHOLD:
                content_ref = self.blob_store.store(html, "text/html")
                event_data["html_ref"] = content_ref
            else:
                # Store inline for small content or when no blob_store
                event_data["html"] = html

            # Publish DOM loaded event
            self.log.append("dom.loaded", event_data)

            self.log.append("crawl.completed", {"url": url})

        except Exception as error:
            self.log.append("crawl.failed", {"url": url, "error": str(error)})
            raise

    async def fetch(self, url: str) -> str:
        """Fetch HTML content from a URL (legacy method for backward compatibility)."""
        # Clear previous requests
        self._intercepted_requests = []

        await self._page.goto(url)
        return await self._page.content()

    def get_intercepted_requests(self) -> List[Dict[str, Any]]:
        """Get list of intercepted network requests."""
        return self._intercepted_requests

    def _handle_request(self, request: Request) -> None:
        """Handle intercepted network request."""
        request_data = {"url": request.url}
        self._intercepted_requests.append(request_data)

        # Publish network.requested event if log is available
        if hasattr(self, "log"):
            self.log.append("network.requested", request_data)

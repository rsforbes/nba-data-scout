"""Playwright-based discovery engine for fetching web content."""

from typing import Any, Dict, List

from playwright.async_api import Request, async_playwright

from nba_data_scout.discovery.discovery_engine import DiscoveryEngine
from nba_data_scout.event_infrastructure.event_log import EventLog


class PlaywrightEngine(DiscoveryEngine):
    """Discovery engine using Playwright for browser automation.

    Publishes events:
    - crawl.started: When starting to fetch a URL
    - network.requested: For each network request made during page load
    - dom.loaded: When HTML content is loaded
    - crawl.completed: When fetch completes successfully
    - crawl.failed: When fetch fails
    """

    def __init__(self, event_log: EventLog):
        super().__init__(event_log)
        self.browser = None
        self._playwright = None
        self._page = None
        self._intercepted_requests: List[Dict[str, Any]] = []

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

            # Publish DOM loaded event
            self.log.append(
                "dom.loaded", {"url": url, "html": html, "html_length": len(html)}
            )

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

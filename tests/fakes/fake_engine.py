"""Fake discovery engine for testing."""

from nba_data_scout.discovery.discovery_engine import DiscoveryEngine
from nba_data_scout.event_log.event_log import EventLog
from nba_data_scout.storage.blob_store import BlobStore


class FakeEngine(DiscoveryEngine):
    """Fake engine that simulates discovery without real browser.

    Allows tests to control what URLs are "discovered" by providing
    a mapping of url -> list of discovered links.
    """

    def __init__(
        self,
        event_log: EventLog,
        blob_store: BlobStore,
        url_map: dict[str, list[str]] = None,
    ):
        """Initialize fake engine.

        Args:
            event_log: Event log for publishing events
            blob_store: Blob store for content (unused in fake)
            url_map: Mapping of url -> list of discovered URLs
                     e.g., {"https://example.com": ["https://example.com/page1"]}
        """
        super().__init__(event_log)
        self.blob_store = blob_store
        self.url_map = url_map or {}
        self.discovered_urls: list[str] = []  # Track what we crawled
        self.started = False

    async def start(self) -> None:
        """Start the engine."""
        self.started = True

    async def stop(self) -> None:
        """Stop the engine."""
        self.started = False

    async def discover(self, url: str) -> None:
        """Simulate discovering a URL.

        Args:
            url: URL to discover
        """
        if not self.started:
            raise RuntimeError("Engine not started")

        # Track that we crawled this URL
        self.discovered_urls.append(url)

        # Publish crawl.started
        self.log.append("crawl.started", {"url": url})

        # Simulate discovering links from this URL
        discovered_links = self.url_map.get(url, [])

        # Create fake HTML with links
        link_tags = [f'<a href="{link}">Link</a>' for link in discovered_links]
        html = f"<html><body>{''.join(link_tags)}</body></html>"

        # Publish dom.loaded (so inspectors can extract links)
        self.log.append(
            "dom.loaded",
            {
                "url": url,
                "html": html,
            },
        )

        # Publish crawl.completed
        self.log.append("crawl.completed", {"url": url})

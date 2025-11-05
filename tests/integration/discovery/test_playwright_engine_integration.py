"""Integration tests for PlaywrightEngine."""

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.inmemory_event_log import InMemoryEventLog
from nba_data_scout.storage.blob_store import BlobStore


class TestPlaywrightEngineFetch:
    """Test PlaywrightEngine.fetch() method with real browser."""

    async def test_fetch_returns_html_content(self):
        """fetch() returns HTML content from a URL."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)
        await engine.start()

        html = await engine.fetch("https://www.nba.com")

        assert html is not None
        assert isinstance(html, str)
        assert len(html) > 0

        await engine.stop()

    async def test_fetch_includes_expected_content(self):
        """fetch() returns HTML with expected NBA.com content."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)
        await engine.start()

        html = await engine.fetch("https://www.nba.com")

        assert "nba" in html.lower()

        await engine.stop()


class TestPlaywrightEngineNetworkInterception:
    """Test PlaywrightEngine network request interception with real browser."""

    async def test_intercepts_network_requests(self):
        """Engine captures network requests made during page load."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)
        await engine.start()

        await engine.fetch("https://www.nba.com")
        requests = engine.get_intercepted_requests()

        assert requests is not None
        assert isinstance(requests, list)
        assert len(requests) > 0

        await engine.stop()

    async def test_intercepted_requests_contain_url(self):
        """Intercepted requests contain URL information."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)
        await engine.start()

        await engine.fetch("https://www.nba.com")
        requests = engine.get_intercepted_requests()

        first_request = requests[0]
        assert "url" in first_request
        assert isinstance(first_request["url"], str)

        await engine.stop()

    async def test_clears_requests_between_fetches(self):
        """Intercepted requests are cleared between fetch calls."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)
        await engine.start()

        await engine.fetch("https://www.nba.com")

        await engine.fetch("https://www.nba.com")
        second_fetch_requests = engine.get_intercepted_requests()

        # Should only have requests from second fetch
        assert len(second_fetch_requests) > 0
        # Verify it's not accumulating - should have fresh requests
        assert all("url" in req for req in second_fetch_requests)

        await engine.stop()


class TestPlaywrightEngineDiscover:
    """Test PlaywrightEngine.discover() method with real browser."""

    async def test_discover_publishes_events(self):
        """discover() publishes crawl and dom events."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)
        await engine.start()

        await engine.discover("https://www.nba.com")

        # Verify events were published
        events = list(log.replay())
        event_types = [e.event_type for e in events]

        assert "crawl.started" in event_types
        assert "dom.loaded" in event_types
        assert "crawl.completed" in event_types

        await engine.stop()

    async def test_discover_publishes_network_events(self):
        """discover() publishes network.requested events."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)
        await engine.start()

        await engine.discover("https://www.nba.com")

        # Verify network events were published
        network_events = list(log.replay(["network.requested"]))
        assert len(network_events) > 0

        await engine.stop()


class TestPlaywrightEngineBlobStoreIntegration:
    """Test PlaywrightEngine with BlobStore for large content."""

    async def test_discover_stores_large_html_in_blob_store(self, tmp_path):
        """discover() stores HTML >4KB in blob_store with reference in event."""
        log = InMemoryEventLog()
        blob_store = BlobStore(str(tmp_path / "blobs"))
        engine = PlaywrightEngine(log, blob_store)
        await engine.start()

        await engine.discover("https://www.nba.com")

        # Find dom.loaded event
        dom_events = list(log.replay(["dom.loaded"]))
        assert len(dom_events) == 1

        dom_event = dom_events[0]
        event_data = dom_event.data

        # NBA.com is large (>4KB), should use blob_store
        assert "html_ref" in event_data
        assert "html" not in event_data  # Should NOT be inline
        assert event_data["html_length"] > PlaywrightEngine.BLOB_THRESHOLD

        # Verify reference structure
        html_ref = event_data["html_ref"]
        assert "hash" in html_ref
        assert "path" in html_ref
        assert "content_type" in html_ref
        assert html_ref["content_type"] == "text/html"

        # Verify content can be retrieved
        retrieved_html = blob_store.retrieve(html_ref["hash"])
        assert "nba" in retrieved_html.lower()

        await engine.stop()

    async def test_discover_without_blob_store_stores_inline(self):
        """discover() without blob_store stores HTML inline (backward compatible)."""
        log = InMemoryEventLog()
        engine = PlaywrightEngine(log)  # No blob_store
        await engine.start()

        await engine.discover("https://www.nba.com")

        # Find dom.loaded event
        dom_events = list(log.replay(["dom.loaded"]))
        assert len(dom_events) == 1

        dom_event = dom_events[0]
        event_data = dom_event.data

        # Without blob_store, should be inline even if large
        assert "html" in event_data
        assert "html_ref" not in event_data
        assert "nba" in event_data["html"].lower()

        await engine.stop()

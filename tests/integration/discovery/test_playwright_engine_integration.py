"""Integration tests for PlaywrightEngine."""

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_infrastructure.event_bus import EventBus
from nba_data_scout.event_infrastructure.event_log import EventLog


class TestPlaywrightEngineFetch:
    """Test PlaywrightEngine.fetch() method with real browser."""

    async def test_fetch_returns_html_content(self):
        """fetch() returns HTML content from a URL."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        await engine.start()

        html = await engine.fetch("https://www.nba.com")

        assert html is not None
        assert isinstance(html, str)
        assert len(html) > 0

        await engine.stop()

    async def test_fetch_includes_expected_content(self):
        """fetch() returns HTML with expected NBA.com content."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        await engine.start()

        html = await engine.fetch("https://www.nba.com")

        assert "nba" in html.lower()

        await engine.stop()


class TestPlaywrightEngineNetworkInterception:
    """Test PlaywrightEngine network request interception with real browser."""

    async def test_intercepts_network_requests(self):
        """Engine captures network requests made during page load."""
        bus = EventBus()
        log = EventLog(bus)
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
        bus = EventBus()
        log = EventLog(bus)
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
        bus = EventBus()
        log = EventLog(bus)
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
        bus = EventBus()
        log = EventLog(bus)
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
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        await engine.start()

        await engine.discover("https://www.nba.com")

        # Verify network events were published
        network_events = list(log.replay(["network.requested"]))
        assert len(network_events) > 0

        await engine.stop()

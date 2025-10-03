"""Unit tests for PlaywrightEngine discovery engine.

These tests verify the public API and interface compliance without testing
Playwright's internal implementation. Tests are organized by feature:

- TestPlaywrightEngineInterface: Core interface compliance (DiscoveryEngine ABC)
- TestPlaywrightEngineNetworkInterception: Network request interception API
- TestPlaywrightEngineLegacyFetchMethod: Backward compatibility methods

Note: Actual Playwright browser behavior and event publishing are tested in
integration tests (tests/integration/discovery/test_playwright_engine_integration.py).
"""

from nba_data_scout.discovery.discovery_engine import DiscoveryEngine
from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_infrastructure.event_bus import EventBus
from nba_data_scout.event_infrastructure.event_log import EventLog


class TestPlaywrightEngineInterface:
    """Test PlaywrightEngine conforms to DiscoveryEngine interface."""

    def test_can_be_instantiated(self):
        """PlaywrightEngine can be instantiated with event_log."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert engine is not None

    def test_inherits_from_discovery_engine(self):
        """PlaywrightEngine inherits from DiscoveryEngine ABC."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert isinstance(engine, DiscoveryEngine)

    def test_stores_event_log_reference(self):
        """PlaywrightEngine stores reference to event log."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert engine.log is log

    def test_has_discover_method(self):
        """PlaywrightEngine has async discover() method."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert hasattr(engine, "discover")
        assert callable(engine.discover)

    def test_has_browser_property(self):
        """PlaywrightEngine has browser property."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert hasattr(engine, "browser")

    def test_browser_starts_as_none(self):
        """PlaywrightEngine browser property starts as None."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert engine.browser is None

    def test_has_start_method(self):
        """PlaywrightEngine has async start() method."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert hasattr(engine, "start")
        assert callable(engine.start)

    def test_has_stop_method(self):
        """PlaywrightEngine has async stop() method."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert hasattr(engine, "stop")
        assert callable(engine.stop)


class TestPlaywrightEngineNetworkInterception:
    """Test PlaywrightEngine network interception interface."""

    def test_has_get_intercepted_requests_method(self):
        """PlaywrightEngine has get_intercepted_requests() method."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert hasattr(engine, "get_intercepted_requests")
        assert callable(engine.get_intercepted_requests)

    def test_get_intercepted_requests_returns_list(self):
        """get_intercepted_requests() returns a list."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        requests = engine.get_intercepted_requests()
        assert isinstance(requests, list)

    def test_intercepted_requests_starts_empty(self):
        """Intercepted requests list starts empty."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        requests = engine.get_intercepted_requests()
        assert len(requests) == 0


class TestPlaywrightEngineLegacyFetchMethod:
    """Test PlaywrightEngine legacy fetch() method interface."""

    def test_has_fetch_method(self):
        """PlaywrightEngine has async fetch() method for backward compatibility."""
        bus = EventBus()
        log = EventLog(bus)
        engine = PlaywrightEngine(log)
        assert hasattr(engine, "fetch")
        assert callable(engine.fetch)

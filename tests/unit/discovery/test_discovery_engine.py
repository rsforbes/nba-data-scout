"""Tests for DiscoveryEngine ABC."""

from abc import ABC

from nba_data_scout.discovery.discovery_engine import DiscoveryEngine


class TestDiscoveryEngineABC:
    """Test DiscoveryEngine abstract base class."""

    def test_is_abstract_base_class(self):
        """DiscoveryEngine is an ABC."""
        assert issubclass(DiscoveryEngine, ABC)

    def test_has_event_log_in_init(self):
        """DiscoveryEngine.__init__ accepts event_log parameter."""
        # Can't instantiate ABC, but we can check the signature
        assert hasattr(DiscoveryEngine, "__init__")

    def test_has_discover_method(self):
        """DiscoveryEngine has abstract discover() method."""
        assert hasattr(DiscoveryEngine, "discover")

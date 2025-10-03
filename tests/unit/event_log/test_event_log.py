"""Unit tests for EventLog ABC."""

from abc import ABC

from nba_data_scout.event_log.event_log import EventLog


class TestEventLogABC:
    """Test EventLog abstract base class."""

    def test_is_abstract_base_class(self):
        """EventLog is an ABC."""
        assert issubclass(EventLog, ABC)

    def test_has_append_method(self):
        """EventLog has abstract append() method."""
        assert hasattr(EventLog, "append")

    def test_has_subscribe_method(self):
        """EventLog has abstract subscribe() method."""
        assert hasattr(EventLog, "subscribe")

    def test_has_replay_method(self):
        """EventLog has abstract replay() method."""
        assert hasattr(EventLog, "replay")

    def test_has_close_method(self):
        """EventLog has abstract close() method."""
        assert hasattr(EventLog, "close")

    def test_has_supports_replay_method(self):
        """EventLog has supports_replay() method."""
        assert hasattr(EventLog, "supports_replay")

    def test_supports_replay_defaults_to_true(self):
        """EventLog.supports_replay() defaults to True."""
        # Can't instantiate ABC, but we can check via a concrete implementation
        from nba_data_scout.event_log.inmemory_event_log import InMemoryEventLog

        log = InMemoryEventLog()
        assert log.supports_replay() is True

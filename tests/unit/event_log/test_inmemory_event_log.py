"""Unit tests for InMemoryEventLog implementation.

Tests are organized by feature area:

- TestInMemoryEventLogInterface: Core interface compliance (EventLog ABC)
- TestInMemoryEventLogAppend: Event storage and persistence
- TestInMemoryEventLogSubscribe: Pub/sub notification system
- TestInMemoryEventLogReplay: Event replay and filtering
- TestInMemoryEventLogSupportsReplay: Replay capability flag
- TestInMemoryEventLogClose: Resource cleanup
"""

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog
from nba_data_scout.event_log.inmemory_event_log import InMemoryEventLog


class TestInMemoryEventLogInterface:
    """Test InMemoryEventLog implements EventLog interface."""

    def test_implements_event_log_interface(self):
        """InMemoryEventLog implements EventLog ABC."""
        log = InMemoryEventLog()
        assert isinstance(log, EventLog)

    def test_has_append_method(self):
        """InMemoryEventLog has append() method."""
        log = InMemoryEventLog()
        assert hasattr(log, "append")
        assert callable(log.append)

    def test_has_subscribe_method(self):
        """InMemoryEventLog has subscribe() method."""
        log = InMemoryEventLog()
        assert hasattr(log, "subscribe")
        assert callable(log.subscribe)

    def test_has_replay_method(self):
        """InMemoryEventLog has replay() method."""
        log = InMemoryEventLog()
        assert hasattr(log, "replay")
        assert callable(log.replay)

    def test_has_close_method(self):
        """InMemoryEventLog has close() method."""
        log = InMemoryEventLog()
        assert hasattr(log, "close")
        assert callable(log.close)

    def test_has_supports_replay_method(self):
        """InMemoryEventLog has supports_replay() method."""
        log = InMemoryEventLog()
        assert hasattr(log, "supports_replay")
        assert callable(log.supports_replay)


class TestInMemoryEventLogAppend:
    """Test InMemoryEventLog.append() stores events."""

    def test_append_stores_event(self):
        """append() stores event in memory."""
        log = InMemoryEventLog()

        log.append("test.event", {"data": "value"})

        events = list(log.replay())
        assert len(events) == 1
        assert events[0].event_type == "test.event"
        assert events[0].data == {"data": "value"}

    def test_append_multiple_events(self):
        """append() stores multiple events in order."""
        log = InMemoryEventLog()

        log.append("event.one", {"num": 1})
        log.append("event.two", {"num": 2})
        log.append("event.three", {"num": 3})

        events = list(log.replay())
        assert len(events) == 3
        assert events[0].data["num"] == 1
        assert events[1].data["num"] == 2
        assert events[2].data["num"] == 3

    def test_append_creates_event_with_timestamp(self):
        """append() creates Event with UTC timestamp."""
        log = InMemoryEventLog()

        log.append("test.event", {"data": "value"})

        events = list(log.replay())
        assert events[0].timestamp is not None
        assert events[0].timestamp.tzinfo is not None  # timezone-aware


class TestInMemoryEventLogSubscribe:
    """Test InMemoryEventLog.subscribe() notifies subscribers."""

    def test_subscribe_notifies_handler(self):
        """subscribe() calls handler when event is appended."""
        log = InMemoryEventLog()
        received_events: list[Event] = []

        log.subscribe("test.event", lambda e: received_events.append(e))
        log.append("test.event", {"data": "value"})

        assert len(received_events) == 1
        assert received_events[0].event_type == "test.event"

    def test_subscribe_only_notifies_matching_type(self):
        """subscribe() only notifies for matching event types."""
        log = InMemoryEventLog()
        received_events: list[Event] = []

        log.subscribe("event.one", lambda e: received_events.append(e))
        log.append("event.one", {"data": "value"})
        log.append("event.two", {"data": "other"})

        assert len(received_events) == 1
        assert received_events[0].event_type == "event.one"

    def test_subscribe_multiple_handlers(self):
        """subscribe() supports multiple handlers for same event type."""
        log = InMemoryEventLog()
        received_one: list[Event] = []
        received_two: list[Event] = []

        log.subscribe("test.event", lambda e: received_one.append(e))
        log.subscribe("test.event", lambda e: received_two.append(e))
        log.append("test.event", {"data": "value"})

        assert len(received_one) == 1
        assert len(received_two) == 1


class TestInMemoryEventLogReplay:
    """Test InMemoryEventLog.replay() returns stored events."""

    def test_replay_returns_all_events(self):
        """replay() returns all stored events."""
        log = InMemoryEventLog()

        log.append("event.one", {"num": 1})
        log.append("event.two", {"num": 2})

        events = list(log.replay())
        assert len(events) == 2

    def test_replay_filters_by_event_type(self):
        """replay() can filter by event types."""
        log = InMemoryEventLog()

        log.append("event.one", {"num": 1})
        log.append("event.two", {"num": 2})
        log.append("event.one", {"num": 3})

        events = list(log.replay(["event.one"]))
        assert len(events) == 2
        assert all(e.event_type == "event.one" for e in events)

    def test_replay_returns_generator(self):
        """replay() returns a generator."""
        log = InMemoryEventLog()

        log.append("test.event", {"data": "value"})

        replay_result = log.replay()
        assert hasattr(replay_result, "__iter__")
        assert hasattr(replay_result, "__next__")


class TestInMemoryEventLogSupportsReplay:
    """Test InMemoryEventLog.supports_replay()."""

    def test_supports_replay_returns_true(self):
        """supports_replay() returns True for in-memory storage."""
        log = InMemoryEventLog()
        assert log.supports_replay() is True


class TestInMemoryEventLogClose:
    """Test InMemoryEventLog.close()."""

    def test_close_does_not_raise(self):
        """close() completes without error."""
        log = InMemoryEventLog()
        log.close()  # Should not raise

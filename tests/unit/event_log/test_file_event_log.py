"""Unit tests for FileEventLog implementation.

Tests are organized by feature area:

- TestFileEventLogInterface: Core interface compliance (EventLog ABC)
- TestFileEventLogAppend: JSONL file persistence and format
- TestFileEventLogSubscribe: Pub/sub notification system
- TestFileEventLogReplay: Event replay from file storage
- TestFileEventLogSupportsReplay: Replay capability flag
- TestFileEventLogClose: File handle cleanup and flush
"""

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog
from nba_data_scout.event_log.file_event_log import FileEventLog


class TestFileEventLogInterface:
    """Test FileEventLog implements EventLog interface."""

    def test_implements_event_log_interface(self, tmp_path):
        """FileEventLog implements EventLog ABC."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        assert isinstance(log, EventLog)
        log.close()

    def test_has_append_method(self, tmp_path):
        """FileEventLog has append() method."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        assert hasattr(log, "append")
        assert callable(log.append)
        log.close()

    def test_has_subscribe_method(self, tmp_path):
        """FileEventLog has subscribe() method."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        assert hasattr(log, "subscribe")
        assert callable(log.subscribe)
        log.close()

    def test_has_replay_method(self, tmp_path):
        """FileEventLog has replay() method."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        assert hasattr(log, "replay")
        assert callable(log.replay)
        log.close()

    def test_has_close_method(self, tmp_path):
        """FileEventLog has close() method."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        assert hasattr(log, "close")
        assert callable(log.close)
        log.close()


class TestFileEventLogAppend:
    """Test FileEventLog.append() persists events to file."""

    def test_append_creates_file(self, tmp_path):
        """append() creates JSONL file if it doesn't exist."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))

        log.append("test.event", {"data": "value"})
        log.close()

        assert log_file.exists()

    def test_append_writes_jsonl_format(self, tmp_path):
        """append() writes events in JSON Lines format."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))

        log.append("test.event", {"data": "value"})
        log.close()

        content = log_file.read_text()
        assert '{"timestamp":' in content
        assert '"event_type": "test.event"' in content
        assert '"data": {"data": "value"}' in content

    def test_append_multiple_events(self, tmp_path):
        """append() writes multiple events, one per line."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))

        log.append("event.one", {"num": 1})
        log.append("event.two", {"num": 2})
        log.close()

        lines = log_file.read_text().strip().split("\n")
        assert len(lines) == 2

    def test_append_persists_across_instances(self, tmp_path):
        """append() persists events across FileEventLog instances."""
        log_file = tmp_path / "events.jsonl"

        # First instance writes events
        log1 = FileEventLog(str(log_file))
        log1.append("event.one", {"num": 1})
        log1.close()

        # Second instance can read them
        log2 = FileEventLog(str(log_file))
        events = list(log2.replay())
        log2.close()

        assert len(events) == 1
        assert events[0].event_type == "event.one"


class TestFileEventLogSubscribe:
    """Test FileEventLog.subscribe() notifies subscribers."""

    def test_subscribe_notifies_handler(self, tmp_path):
        """subscribe() calls handler when event is appended."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        received_events: list[Event] = []

        log.subscribe("test.event", lambda e: received_events.append(e))
        log.append("test.event", {"data": "value"})
        log.close()

        assert len(received_events) == 1
        assert received_events[0].event_type == "test.event"

    def test_subscribe_only_notifies_matching_type(self, tmp_path):
        """subscribe() only notifies for matching event types."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        received_events: list[Event] = []

        log.subscribe("event.one", lambda e: received_events.append(e))
        log.append("event.one", {"data": "value"})
        log.append("event.two", {"data": "other"})
        log.close()

        assert len(received_events) == 1
        assert received_events[0].event_type == "event.one"


class TestFileEventLogReplay:
    """Test FileEventLog.replay() reads events from file."""

    def test_replay_reads_from_file(self, tmp_path):
        """replay() reads events from JSONL file."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))

        log.append("event.one", {"num": 1})
        log.append("event.two", {"num": 2})

        events = list(log.replay())
        log.close()

        assert len(events) == 2
        assert events[0].event_type == "event.one"
        assert events[1].event_type == "event.two"

    def test_replay_filters_by_event_type(self, tmp_path):
        """replay() can filter by event types."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))

        log.append("event.one", {"num": 1})
        log.append("event.two", {"num": 2})
        log.append("event.one", {"num": 3})

        events = list(log.replay(["event.one"]))
        log.close()

        assert len(events) == 2
        assert all(e.event_type == "event.one" for e in events)

    def test_replay_handles_empty_file(self, tmp_path):
        """replay() handles empty file gracefully."""
        log_file = tmp_path / "events.jsonl"
        log_file.touch()  # Create empty file

        log = FileEventLog(str(log_file))
        events = list(log.replay())
        log.close()

        assert len(events) == 0


class TestFileEventLogSupportsReplay:
    """Test FileEventLog.supports_replay()."""

    def test_supports_replay_returns_true(self, tmp_path):
        """supports_replay() returns True for file storage."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))
        assert log.supports_replay() is True
        log.close()


class TestFileEventLogClose:
    """Test FileEventLog.close() cleans up resources."""

    def test_close_flushes_to_disk(self, tmp_path):
        """close() ensures all events are written to disk."""
        log_file = tmp_path / "events.jsonl"
        log = FileEventLog(str(log_file))

        log.append("test.event", {"data": "value"})
        log.close()

        # Should be readable after close
        content = log_file.read_text()
        assert "test.event" in content

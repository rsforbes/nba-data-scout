"""File-based EventLog implementation using JSON Lines format."""

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Generator, List, Optional

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog


class FileEventLog(EventLog):
    """File-based event log with pub/sub and full replay capability.

    This implementation:
    - Writes events to disk in JSONL (JSON Lines) format
    - Provides immediate pub/sub notifications (push-based)
    - Supports full event replay from file
    - Persists events across restarts

    Best for:
    - Development with persistence
    - Single-process production
    - Human-readable audit trails
    - Debugging and analysis

    Note: Not suitable for high-throughput scenarios or distributed systems.
    For those use cases, consider SQLite, Kafka, or Redis Streams.
    """

    def __init__(self, filepath: str):
        """Initialize FileEventLog.

        Args:
            filepath: Path to JSONL file for storing events.
                     File is created if it doesn't exist.
        """
        self.filepath = Path(filepath)
        self._subscribers: dict[str, List[Callable[[Event], None]]] = defaultdict(list)
        self._file = self.filepath.open(  # pylint: disable=consider-using-with
            "a", encoding="utf-8"
        )

    def append(self, event_type: str, data: dict) -> None:
        """Append event to file and notify subscribers."""
        event = Event(datetime.now(timezone.utc), event_type, data)

        # Write to file (durable storage)
        event_dict = {
            "timestamp": event.timestamp.isoformat(),
            "event_type": event.event_type,
            "data": event.data,
        }
        self._file.write(json.dumps(event_dict) + "\n")
        self._file.flush()  # Ensure written to disk immediately

        # Notify subscribers (push)
        for handler in self._subscribers.get(event_type, []):
            handler(event)

    def subscribe(self, event_type: str, handler: Callable[[Event], None]) -> None:
        """Subscribe to future events of a specific type."""
        self._subscribers[event_type].append(handler)

    def replay(
        self, event_types: Optional[List[str]] = None
    ) -> Generator[Event, None, None]:
        """Replay all events from file."""
        if not self.filepath.exists():
            return

        with open(self.filepath, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():  # Skip empty lines
                    continue

                event_dict = json.loads(line)
                event = Event(
                    timestamp=datetime.fromisoformat(event_dict["timestamp"]),
                    event_type=event_dict["event_type"],
                    data=event_dict["data"],
                )

                if event_types is None or event.event_type in event_types:
                    yield event

    def close(self) -> None:
        """Close file handle."""
        if hasattr(self, "_file") and self._file:
            self._file.close()

    def supports_replay(self) -> bool:
        """File storage supports full replay."""
        return True

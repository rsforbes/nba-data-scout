"""In-memory EventLog implementation with full replay capability."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable, Generator, List, Optional

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog


class InMemoryEventLog(EventLog):
    """In-memory event log with pub/sub and full replay capability.

    This implementation stores all events in memory and provides:
    - Immediate pub/sub notifications (push-based)
    - Full event replay capability
    - No persistence (events lost on restart)

    Best for:
    - Development and testing
    - Single-process applications
    - When persistence is not required
    """

    def __init__(self):
        self._events: List[Event] = []
        self._subscribers: dict[str, List[Callable[[Event], None]]] = defaultdict(list)

    def append(self, event_type: str, data: dict) -> None:
        """Append event to memory and notify subscribers."""
        event = Event(datetime.now(timezone.utc), event_type, data)
        self._events.append(event)

        # Notify subscribers (push)
        for handler in self._subscribers.get(event_type, []):
            handler(event)

    def subscribe(self, event_type: str, handler: Callable[[Event], None]) -> None:
        """Subscribe to future events of a specific type."""
        self._subscribers[event_type].append(handler)

    def replay(
        self, event_types: Optional[List[str]] = None
    ) -> Generator[Event, None, None]:
        """Replay all events from memory."""
        for event in self._events:
            if event_types is None or event.event_type in event_types:
                yield event

    def close(self) -> None:
        """No cleanup needed for in-memory storage."""

    def supports_replay(self) -> bool:
        """In-memory storage supports full replay."""
        return True

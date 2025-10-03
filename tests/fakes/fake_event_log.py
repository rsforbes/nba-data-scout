"""Fake EventLog for testing components that depend on EventLog.

This is a minimal, in-memory implementation used ONLY for testing other
components. For testing EventLog implementations themselves, see
tests/unit/event_log/.

The fake provides a known-good implementation that allows tests to focus
on the component being tested rather than the EventLog implementation.
"""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable, Generator, List, Optional

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog


class FakeEventLog(EventLog):
    """Minimal EventLog implementation for testing other components.

    This fake provides:
    - Public events list for test assertions
    - Public subscribers dict for test assertions
    - Minimal, predictable behavior
    - No complex logic that could mask bugs in tested component

    Example:
        log = FakeEventLog()
        engine = PlaywrightEngine(log)

        await engine.discover('https://example.com')

        # Assert events were published
        assert len(log.events) == 3
        assert log.events[0].event_type == 'crawl.started'
    """

    def __init__(self):
        self.events: List[Event] = []  # Public for test assertions
        self.subscribers: dict[str, List[Callable]] = defaultdict(
            list
        )  # Public for test assertions

    def append(self, event_type: str, data: dict) -> None:
        """Append event and notify subscribers."""
        event = Event(datetime.now(timezone.utc), event_type, data)
        self.events.append(event)

        for handler in self.subscribers.get(event_type, []):
            handler(event)

    def subscribe(self, event_type: str, handler: Callable[[Event], None]) -> None:
        """Subscribe to future events."""
        self.subscribers[event_type].append(handler)

    def replay(
        self, event_types: Optional[List[str]] = None
    ) -> Generator[Event, None, None]:
        """Replay events from memory."""
        for event in self.events:
            if event_types is None or event.event_type in event_types:
                yield event

    def close(self) -> None:
        """No cleanup needed."""

    def supports_replay(self) -> bool:
        """Fake supports replay."""
        return True

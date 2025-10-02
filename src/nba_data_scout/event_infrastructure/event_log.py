import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_infrastructure.event_bus import EventBus


class EventLog:
    """
    Append-only log of immutable events.

    The EventLog stores all events that occur during discovery and provides
    replay and export capabilities. Event publishing (pub/sub) is delegated
    to the EventBus for separation of concerns.

    Historical events can be replayed for analysis or rebuilding state.
    """

    def __init__(self, event_bus: EventBus):
        self._events: List[Event] = []
        self._event_bus = event_bus

    def append(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        Append an event to the log and publish to subscribers via EventBus.

        Args:
            event_type: Type of event (e.g., 'crawl.started', 'link.discovered')
            data: Event-specific data as key-value pairs
        """
        event = Event(
            timestamp=datetime.now(timezone.utc), event_type=event_type, data=data
        )
        self._events.append(event)
        self._event_bus.publish(event)

    def replay(
        self, event_types: Optional[List[str]] = None
    ) -> Generator[Event, None, None]:
        """
        Replay historical events, optionally filtered by type.

        Args:
            event_types: Optional list of event types to filter by.
                        If None, all events are replayed.

        Yields:
            Event: Events from the log matching the filter
        """
        for event in self._events:
            if event_types is None or event.event_type in event_types:
                yield event

    def export(self, filepath: str) -> None:
        """
        Export events to JSONL (JSON Lines) format.

        Each event is written as a single JSON object on its own line.
        Timestamps are serialized in ISO 8601 format.

        Args:
            filepath: Path to output file. Parent directories will be created if needed.
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as f:
            for event in self._events:
                event_dict = {
                    "timestamp": event.timestamp.isoformat(),
                    "event_type": event.event_type,
                    "data": event.data,
                }
                f.write(json.dumps(event_dict) + "\n")

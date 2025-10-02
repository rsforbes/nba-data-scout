from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict


@dataclass(frozen=True)
class Event:
    """
    Immutable event representing a fact that occurred during discovery.

    Events are the foundation of the event-driven architecture. Each event
    captures what happened (event_type), when it happened (timestamp), and
    relevant data about the occurrence.

    Args:
        timestamp: When the event occurred (UTC)
        event_type: Type of event (e.g., 'crawl.started', 'link.discovered')
        data: Event-specific data as key-value pairs
    """

    timestamp: datetime
    event_type: str
    data: Dict[str, Any]

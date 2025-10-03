"""EventLog abstract base class for event storage and pub/sub."""

from abc import ABC, abstractmethod
from typing import Callable, Generator, List, Optional

from nba_data_scout.event_infrastructure.event import Event


class EventLog(ABC):
    """Abstract base class for event logs with storage and pub/sub capabilities.

    EventLog provides a unified interface for:
    1. Appending events to durable storage
    2. Publishing events to subscribers (pub/sub)
    3. Replaying historical events

    Implementations can swap storage backends (in-memory, file, SQLite, Kafka,
    Redis Streams, etc.) while maintaining the same interface.
    """

    @abstractmethod
    def append(self, event_type: str, data: dict) -> None:
        """Append event to log and notify subscribers.

        This method:
        1. Creates an immutable Event with UTC timestamp
        2. Stores event in durable storage (if backend supports it)
        3. Notifies all subscribers for this event_type

        Args:
            event_type: Event type identifier (e.g., 'dom.loaded')
            data: Event-specific data as dictionary
        """

    @abstractmethod
    def subscribe(self, event_type: str, handler: Callable[[Event], None]) -> None:
        """Subscribe to future events of a specific type.

        The handler will be called for each new event of this type.
        Subscription is push-based - handler is called automatically.

        Args:
            event_type: Event type to subscribe to
            handler: Callback function that receives Event objects
        """

    @abstractmethod
    def replay(
        self, event_types: Optional[List[str]] = None
    ) -> Generator[Event, None, None]:
        """Replay historical events from storage.

        Args:
            event_types: Optional list of event types to filter by.
                        If None, replays all events.

        Yields:
            Event objects in chronological order

        Raises:
            NotImplementedError: If backend doesn't support replay
        """

    @abstractmethod
    def close(self) -> None:
        """Clean up connections and resources."""

    def supports_replay(self) -> bool:
        """Does this backend support replay?

        Returns:
            True if replay() is supported, False otherwise
        """
        return True  # Override in implementations that don't support it

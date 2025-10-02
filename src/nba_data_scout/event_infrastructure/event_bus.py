from collections import defaultdict
from typing import Callable, Dict, List

from nba_data_scout.event_infrastructure.event import Event


class EventBus:
    """
    Pub/sub event bus for notifying subscribers of events.

    The EventBus handles subscriptions and notifications, decoupled from
    event storage. This allows the event publishing mechanism to be swapped
    (e.g., in-memory, Redis Pub/Sub, Kafka) without affecting the event log.
    """

    def __init__(self):
        self._subscribers: Dict[str, List[Callable[[Event], None]]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: Callable[[Event], None]) -> None:
        """
        Subscribe to events of a specific type.

        Args:
            event_type: Type of event to subscribe to
            handler: Callback function that receives the event
        """
        self._subscribers[event_type].append(handler)

    def publish(self, event: Event) -> None:
        """
        Publish an event to all subscribers of that event type.

        Args:
            event: The event to publish
        """
        for handler in self._subscribers.get(event.event_type, []):
            handler(event)

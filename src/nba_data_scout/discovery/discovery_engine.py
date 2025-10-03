"""Abstract base class for discovery engines."""

from abc import ABC, abstractmethod

from nba_data_scout.event_infrastructure.event_log import EventLog


class DiscoveryEngine(ABC):
    """Base class for discovery engines that fetch content and publish events."""

    def __init__(self, event_log: EventLog):
        self.log = event_log

    @abstractmethod
    async def discover(self, url: str) -> None:
        """Fetch content from URL and publish events to event log.

        Args:
            url: The URL to discover and fetch content from.
        """

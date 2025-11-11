"""URL deduplication to filter out already-seen URLs."""

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_log.event_log import EventLog


class URLDeduplicator:
    """
    Deduplicates URLs to prevent revisiting the same URL multiple times.

    Subscribes to url.accepted events and publishes:
    - url.duplicate: URLs that have already been seen

    Note: Does not re-publish url.accepted to avoid feedback loops.
    The original url.accepted event should be used by downstream components.
    """

    def __init__(self, event_log: EventLog):
        """
        Initialize URLDeduplicator with event log.

        Args:
            event_log: Event log for pub/sub
        """
        self.event_log = event_log
        self.seen_urls: set[str] = set()

    def _handle_url_accepted(self, event: Event) -> None:
        """Handle url.accepted events and filter duplicates."""
        url = event.data["url"]

        if url in self.seen_urls:
            # Publish url.duplicate
            self.event_log.append(
                event_type="url.duplicate",
                data={
                    "url": url,
                    "discovered_from": event.data.get(
                        "source_url", event.data.get("discovered_from", "unknown")
                    ),
                },
            )
        else:
            # Just mark as seen (don't re-publish to avoid feedback loop)
            self.seen_urls.add(url)

    def start(self) -> None:
        """Start subscribing to url.accepted events."""
        self.event_log.subscribe("url.accepted", self._handle_url_accepted)

    def stop(self) -> None:
        """Stop subscribing to events."""
        # Note: Current EventLog ABC doesn't provide unsubscribe
        # For now, we don't remove the handler
        # This is a known limitation that should be addressed in EventLog

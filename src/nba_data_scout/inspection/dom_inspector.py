"""Base class for DOM content inspectors."""

from abc import ABC, abstractmethod
from typing import Optional

from bs4 import BeautifulSoup

from nba_data_scout.event_log.event_log import EventLog
from nba_data_scout.storage.blob_store import BlobStore


class DOMInspector(ABC):
    """Base class for inspectors that process DOM content.

    Provides common functionality for all DOM-based inspectors:
    - Subscribes to dom.loaded events
    - Parses HTML with BeautifulSoup (from inline or blob_store)
    - Delegates inspection logic to subclasses

    Handles both inline HTML (backward compatible) and blob references
    automatically based on event data structure.

    Subclasses must implement the inspect() method to define
    their specific inspection logic.
    """

    def __init__(self, event_log: EventLog, blob_store: Optional[BlobStore] = None):
        """Initialize DOMInspector.

        Args:
            event_log: EventLog instance for subscribing and publishing events
            blob_store: Optional BlobStore for retrieving large HTML content
        """
        self.log = event_log
        self.blob_store = blob_store
        self.log.subscribe("dom.loaded", self.on_dom_loaded)

    def on_dom_loaded(self, event):
        """Handle dom.loaded events and parse HTML.

        Extracts URL and HTML from event (inline or from blob_store),
        parses with BeautifulSoup, and delegates to subclass-specific
        inspection logic.

        Args:
            event: Event containing url and either:
                   - html (inline, backward compatible)
                   - html_ref (reference to blob_store)
        """
        url = event.data["url"]

        # Get HTML - either inline or from blob_store
        if "html" in event.data:
            html = event.data["html"]
        elif "html_ref" in event.data and self.blob_store:
            html_ref = event.data["html_ref"]
            html = self.blob_store.retrieve(html_ref["hash"])
        else:
            # No HTML available
            return

        soup = BeautifulSoup(html, "html.parser")
        self.inspect(soup, url)

    @abstractmethod
    def inspect(self, soup: BeautifulSoup, url: str) -> None:
        """Inspect parsed HTML content.

        Subclasses implement this method to define their specific
        inspection and discovery logic.

        Args:
            soup: BeautifulSoup parsed HTML
            url: URL of the page being inspected
        """

"""Base class for DOM content inspectors."""

from abc import ABC, abstractmethod

from bs4 import BeautifulSoup

from nba_data_scout.event_log.event_log import EventLog


class DOMInspector(ABC):
    """Base class for inspectors that process DOM content.

    Provides common functionality for all DOM-based inspectors:
    - Subscribes to dom.loaded events
    - Parses HTML with BeautifulSoup
    - Delegates inspection logic to subclasses

    Subclasses must implement the inspect() method to define
    their specific inspection logic.
    """

    def __init__(self, event_log: EventLog):
        """Initialize DOMInspector.

        Args:
            event_log: EventLog instance for subscribing and publishing events
        """
        self.log = event_log
        self.log.subscribe("dom.loaded", self.on_dom_loaded)

    def on_dom_loaded(self, event):
        """Handle dom.loaded events and parse HTML.

        Extracts URL and HTML from event, parses with BeautifulSoup,
        and delegates to subclass-specific inspection logic.

        Args:
            event: Event containing url and html fields
        """
        url = event.data["url"]
        html = event.data["html"]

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

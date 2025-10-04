"""Next.js data inspector for extracting __NEXT_DATA__ from pages."""

import json

from bs4 import BeautifulSoup

from nba_data_scout.event_log.event_log import EventLog


class NextDataInspector:
    """Inspects HTML content and publishes next_data.discovered events.

    Subscribes to dom.loaded events and extracts __NEXT_DATA__ from:
    - <script id="__NEXT_DATA__"> tags containing JSON

    Publishes:
    - next_data.discovered: When __NEXT_DATA__ is successfully extracted
    - next_data.parse_failed: When JSON parsing fails
    """

    def __init__(self, event_log: EventLog):
        """Initialize NextDataInspector.

        Args:
            event_log: EventLog instance for subscribing and publishing events
        """
        self.log = event_log
        self.log.subscribe("dom.loaded", self.on_dom_loaded)

    def on_dom_loaded(self, event):
        """Handle dom.loaded events and extract __NEXT_DATA__.

        Args:
            event: Event containing url and html fields
        """
        url = event.data["url"]
        html = event.data["html"]

        soup = BeautifulSoup(html, "html.parser")
        self.inspect_next_data(soup, url)

    def inspect_next_data(self, soup, url):
        """Inspect HTML for __NEXT_DATA__ and publish events.

        Args:
            soup: BeautifulSoup parsed HTML
            url: URL of the page being inspected
        """
        script_tag = soup.find(
            "script", {"id": "__NEXT_DATA__", "type": "application/json"}
        )

        if not script_tag:
            return

        json_content = script_tag.string

        if not json_content:
            self.log.append(
                "next_data.parse_failed",
                {
                    "url": url,
                    "error": "Empty __NEXT_DATA__ script tag",
                },
            )
            return

        try:
            data = json.loads(json_content)
            self.log.append(
                "next_data.discovered",
                {
                    "url": url,
                    "data": data,
                },
            )
        except json.JSONDecodeError as e:
            self.log.append(
                "next_data.parse_failed",
                {
                    "url": url,
                    "error": str(e),
                },
            )

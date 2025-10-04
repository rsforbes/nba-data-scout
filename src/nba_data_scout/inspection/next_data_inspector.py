"""Next.js data inspector for extracting __NEXT_DATA__ from pages."""

import json

from bs4 import BeautifulSoup

from nba_data_scout.inspection.dom_inspector import DOMInspector


class NextDataInspector(DOMInspector):
    """Inspects HTML content and publishes next_data.discovered events.

    Subscribes to dom.loaded events and extracts __NEXT_DATA__ from:
    - <script id="__NEXT_DATA__"> tags containing JSON

    Publishes:
    - next_data.discovered: When __NEXT_DATA__ is successfully extracted
    - next_data.parse_failed: When JSON parsing fails
    """

    def inspect(self, soup: BeautifulSoup, url: str) -> None:
        """Inspect HTML for __NEXT_DATA__ and publish events.

        Handles multiple __NEXT_DATA__ blocks (though Next.js typically has one).
        Publishes a separate event for each block found.

        Args:
            soup: BeautifulSoup parsed HTML
            url: URL of the page being inspected
        """
        script_tags = soup.find_all(
            "script", {"id": "__NEXT_DATA__", "type": "application/json"}
        )

        for script_tag in script_tags:
            json_content = script_tag.string

            if not json_content:
                self.log.append(
                    "next_data.parse_failed",
                    {
                        "url": url,
                        "error": "Empty __NEXT_DATA__ script tag",
                    },
                )
                continue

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

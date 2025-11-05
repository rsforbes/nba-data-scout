"""Next.js data inspector for extracting __NEXT_DATA__ from pages."""

import json
from typing import Any, Dict

from bs4 import BeautifulSoup

from nba_data_scout.inspection.dom_inspector import DOMInspector


class NextDataInspector(DOMInspector):
    """Inspects HTML content and publishes next_data.discovered events.

    Subscribes to dom.loaded events and extracts __NEXT_DATA__ from:
    - <script id="__NEXT_DATA__"> tags containing JSON

    Large JSON data (>4KB) is automatically stored in BlobStore if available,
    with only a reference stored in the event log.

    Publishes:
    - next_data.discovered: When __NEXT_DATA__ is successfully extracted
    - next_data.parse_failed: When JSON parsing fails
    """

    BLOB_THRESHOLD = 4096  # 4KB - store JSON larger than this in blob_store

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

                # Prepare event data
                json_size = len(json_content.encode("utf-8"))
                event_data: Dict[str, Any] = {
                    "url": url,
                    "json_length": json_size,
                }

                # Store large JSON in blob_store if available
                if self.blob_store and json_size > self.BLOB_THRESHOLD:
                    data_ref = self.blob_store.store(json_content, "application/json")
                    event_data["data_ref"] = data_ref
                else:
                    # Store inline for small content or when no blob_store
                    event_data["data"] = data

                self.log.append("next_data.discovered", event_data)

            except json.JSONDecodeError as e:
                self.log.append(
                    "next_data.parse_failed",
                    {
                        "url": url,
                        "error": str(e),
                    },
                )

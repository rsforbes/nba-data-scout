"""HTML link inspector for extracting links from DOM content."""

from urllib.parse import urljoin

from bs4 import BeautifulSoup

from nba_data_scout.inspection.dom_inspector import DOMInspector


class HTMLLinkInspector(DOMInspector):
    """Inspects HTML content and publishes link.discovered events.

    Subscribes to dom.loaded events and extracts links from:
    - <a href=""> tags (source: html_a_tag)
    - <script src=""> tags (source: html_script)
    - <link href=""> tags (source: html_link)
    """

    LINK_INSPECTORS = [
        {"tag": "a", "attr": "href", "source": "html_a_tag"},
        {"tag": "script", "attr": "src", "source": "html_script"},
        {"tag": "link", "attr": "href", "source": "html_link"},
    ]

    def inspect(self, soup: BeautifulSoup, url: str) -> None:
        """Inspect HTML for links and publish link.discovered events.

        Args:
            soup: BeautifulSoup parsed HTML
            url: URL of the page being inspected
        """
        for inspector in self.LINK_INSPECTORS:
            self.inspect_links(soup, url, **inspector)

    def inspect_links(self, soup, base_url, *, tag, attr, source):
        """Inspect HTML elements for links and publish link.discovered events.

        Args:
            soup: BeautifulSoup parsed HTML
            base_url: Base URL for resolving relative links
            tag: HTML tag name to search for (e.g., 'a', 'script', 'link')
            attr: Attribute name containing the URL (e.g., 'href', 'src')
            source: Source identifier for the event (e.g., 'html_a_tag')
        """
        for element in soup.find_all(tag, **{attr: True}):
            value = element[attr]
            if value:  # Skip empty values
                absolute_url = urljoin(base_url, value)
                self.log.append(
                    "link.discovered",
                    {
                        "url": absolute_url,
                        "source": source,
                        "discovered_from": base_url,
                    },
                )

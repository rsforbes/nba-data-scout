"""Unit tests for HTMLURLInspector.

Tests are organized by feature area:

- TestHTMLURLInspectorInterface: Basic interface and setup
- TestInspectLinks: Unit tests for inspect_links method
- TestHTMLURLInspectorEventPublishing: Event publishing behavior
"""

from bs4 import BeautifulSoup

from tests.fakes.fake_event_log import FakeEventLog


class TestHTMLURLInspectorInterface:
    """Test HTMLURLInspector interface and setup."""

    def test_can_be_instantiated(self):
        """HTMLURLInspector can be instantiated with event_log."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)
        assert inspector is not None

    def test_subscribes_to_dom_loaded(self):
        """HTMLURLInspector subscribes to dom.loaded events."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        _ = HTMLURLInspector(log)

        assert "dom.loaded" in log.subscribers
        assert len(log.subscribers["dom.loaded"]) == 1

    def test_stores_event_log_reference(self):
        """HTMLURLInspector stores reference to event log."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)
        assert inspector.log is log

    def test_has_link_inspectors_configured(self):
        """HTMLURLInspector has LINK_INSPECTORS configuration."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        assert hasattr(HTMLURLInspector, "LINK_INSPECTORS")
        assert len(HTMLURLInspector.LINK_INSPECTORS) == 3

        # Verify expected inspectors are configured
        inspectors = HTMLURLInspector.LINK_INSPECTORS
        tags = [i["tag"] for i in inspectors]
        sources = [i["source"] for i in inspectors]

        assert "a" in tags
        assert "script" in tags
        assert "link" in tags

        assert "html_a_tag" in sources
        assert "html_script" in sources
        assert "html_link" in sources


class TestInspectLinks:
    """Unit tests for inspect_links method."""

    def test_extracts_anchor_links(self):
        """Extracts links from anchor tags with href attribute."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)

        html = '<a href="https://www.nba.com/stats">Stats</a>'
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect_links(
            soup, "https://www.nba.com", tag="a", attr="href", source="html_a_tag"
        )

        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) == 1
        assert link_events[0].data["url"] == "https://www.nba.com/stats"
        assert link_events[0].data["source"] == "html_a_tag"
        assert link_events[0].data["discovered_from"] == "https://www.nba.com"

    def test_extracts_script_links(self):
        """Extracts links from script tags with src attribute."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)

        html = '<script src="https://cdn.nba.com/script.js"></script>'
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect_links(
            soup, "https://www.nba.com", tag="script", attr="src", source="html_script"
        )

        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) == 1
        assert link_events[0].data["url"] == "https://cdn.nba.com/script.js"
        assert link_events[0].data["source"] == "html_script"

    def test_extracts_link_tags(self):
        """Extracts links from link tags with href attribute."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)

        html = '<link rel="stylesheet" href="https://cdn.nba.com/styles.css">'
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect_links(
            soup, "https://www.nba.com", tag="link", attr="href", source="html_link"
        )

        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) == 1
        assert link_events[0].data["url"] == "https://cdn.nba.com/styles.css"
        assert link_events[0].data["source"] == "html_link"

    def test_extracts_multiple_links(self):
        """Extracts multiple links of the same type."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)

        html = """
        <a href="https://www.nba.com/stats">Stats</a>
        <a href="https://www.nba.com/teams">Teams</a>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect_links(
            soup, "https://www.nba.com", tag="a", attr="href", source="html_a_tag"
        )

        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) == 2

    def test_handles_relative_urls(self):
        """Converts relative URLs to absolute URLs."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)

        html = '<a href="/stats/teams">Team Stats</a>'
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect_links(
            soup, "https://www.nba.com", tag="a", attr="href", source="html_a_tag"
        )

        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) == 1
        assert link_events[0].data["url"] == "https://www.nba.com/stats/teams"

    def test_skips_empty_attribute_value(self):
        """Skips elements with empty attribute values."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)

        html = '<a href="">Empty</a>'
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect_links(
            soup, "https://www.nba.com", tag="a", attr="href", source="html_a_tag"
        )

        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) == 0

    def test_skips_elements_without_attribute(self):
        """Skips elements without the specified attribute."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        inspector = HTMLURLInspector(log)

        html = "<a>No href</a>"
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect_links(
            soup, "https://www.nba.com", tag="a", attr="href", source="html_a_tag"
        )

        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) == 0


class TestHTMLURLInspectorEventPublishing:
    """Test HTMLURLInspector event publishing behavior."""

    def test_publishes_link_discovered_events(self):
        """Publishes url.discovered events for each link found."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        _ = HTMLURLInspector(log)

        html = '<a href="https://www.nba.com/stats">Stats</a>'
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        assert any(e.event_type == "url.discovered" for e in log.events)

    def test_event_contains_required_fields(self):
        """url.discovered events contain url, source, and discovered_from."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        _ = HTMLURLInspector(log)

        html = '<a href="https://www.nba.com/stats">Stats</a>'
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        link_event = [e for e in log.events if e.event_type == "url.discovered"][0]
        assert "url" in link_event.data
        assert "source" in link_event.data
        assert "discovered_from" in link_event.data

    def test_handles_malformed_html(self):
        """Handles malformed HTML gracefully."""
        from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

        log = FakeEventLog()
        _ = HTMLURLInspector(log)

        html = '<a href="https://www.nba.com/stats">Unclosed tag'
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        # Should still extract the link even with malformed HTML
        link_events = [e for e in log.events if e.event_type == "url.discovered"]
        assert len(link_events) >= 1

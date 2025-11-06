"""
Unit tests for JavascriptLinkInspector.

Tests are organized by feature:
- TestJavascriptLinkInspectorInterface: Basic interface and setup
- TestJavascriptLinkInspectorExtraction: Link extraction from JavaScript
- TestJavascriptLinkInspectorPatterns: Different URL patterns
- TestJavascriptLinkInspectorEventPublishing: Event publishing behavior
"""

from bs4 import BeautifulSoup

from tests.fakes.fake_event_log import FakeEventLog


class TestJavascriptLinkInspectorInterface:
    """Test JavascriptLinkInspector interface and setup."""

    def test_can_be_instantiated(self):
        """JavascriptLinkInspector can be instantiated with event_log."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)
        assert inspector is not None

    def test_subscribes_to_dom_loaded(self):
        """JavascriptLinkInspector subscribes to dom.loaded events."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        _ = JavascriptLinkInspector(log)

        assert "dom.loaded" in log.subscribers
        assert len(log.subscribers["dom.loaded"]) >= 1

    def test_stores_event_log_reference(self):
        """JavascriptLinkInspector stores reference to event log."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)
        assert inspector.log is log


class TestJavascriptLinkInspectorExtraction:
    """Test link extraction from JavaScript."""

    def test_extracts_fetch_urls(self):
        """Extracts URLs from fetch() calls."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <html>
        <script>
        fetch('https://api.nba.com/v1/games')
            .then(response => response.json())
        </script>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 1
        assert events[0].data["url"] == "https://api.nba.com/v1/games"
        assert events[0].data["source"] == "js_fetch"

    def test_extracts_absolute_urls(self):
        """Extracts absolute HTTP/HTTPS URLs."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <script>
        const url = "https://core-api.nba.com/cp/api/v1.9/feeds/rollingschedule";
        </script>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 1
        assert "core-api.nba.com" in events[0].data["url"]

    def test_extracts_api_paths(self):
        """Extracts relative API paths."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <script>
        const endpoint = "/api/v1/players";
        </script>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 1
        assert events[0].data["url"] == "https://www.nba.com/api/v1/players"

    def test_handles_multiple_scripts(self):
        """Extracts from multiple script tags."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <html>
        <script>fetch('https://api1.nba.com/data')</script>
        <script>fetch('https://api2.nba.com/stats')</script>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 2
        urls = [e.data["url"] for e in events]
        assert "https://api1.nba.com/data" in urls
        assert "https://api2.nba.com/stats" in urls

    def test_skips_page_without_apis(self):
        """Skips pages with no API endpoints."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <html>
        <script>console.log('hello');</script>
        </html>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 0

    def test_deduplicates_same_url(self):
        """Deduplicates same URL found multiple times."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <script>
        fetch('https://api.nba.com/v1/games');
        fetch('https://api.nba.com/v1/games');
        </script>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 1  # Deduplicated


class TestJavascriptLinkInspectorPatterns:
    """Test different API URL pattern detection."""

    def test_extracts_nba_api_patterns(self):
        """Extracts NBA.com API patterns."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <script>
        // Various NBA API patterns
        fetch("https://stats.nba.com/stats/playergamelog");
        fetch("https://cdn.nba.com/static/json/liveData/scoreboard.json");
        fetch("/api/v2/games/schedule");
        </script>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 3

    def test_extracts_json_endpoints(self):
        """Extracts .json endpoints."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <script>
        const data = "https://cdn.nba.com/data/scoreboard.json";
        </script>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 1
        assert events[0].data["url"].endswith(".json")

    def test_extracts_api_with_query_params(self):
        """Extracts APIs with query parameters."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        inspector = JavascriptLinkInspector(log)

        html = """
        <script>
        fetch("https://api.nba.com/games?season=2024&date=today");
        </script>
        """
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 1
        assert "season=2024" in events[0].data["url"]


class TestJavascriptLinkInspectorEventPublishing:
    """Test event publishing behavior."""

    def test_publishes_api_discovered_events(self):
        """Publishes link.discovered events when APIs found."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        _ = JavascriptLinkInspector(log)

        html = '<script>fetch("https://api.nba.com/v1/test")</script>'
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        events = [e for e in log.events if e.event_type == "link.discovered"]
        assert len(events) == 1

    def test_event_contains_required_fields(self):
        """link.discovered events contain required fields."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        _ = JavascriptLinkInspector(log)

        html = '<script>fetch("https://api.nba.com/v1/test")</script>'
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        event = [e for e in log.events if e.event_type == "link.discovered"][0]
        assert "url" in event.data
        assert "source" in event.data
        assert "discovered_from" in event.data

    def test_event_includes_discovered_from_url(self):
        """Events include the page URL where API was discovered."""
        from nba_data_scout.inspection.javascript_link_inspector import (
            JavascriptLinkInspector,
        )

        log = FakeEventLog()
        _ = JavascriptLinkInspector(log)

        page_url = "https://www.nba.com/game/123"
        html = '<script>fetch("https://api.nba.com/v1/test")</script>'
        log.append("dom.loaded", {"url": page_url, "html": html})

        event = [e for e in log.events if e.event_type == "link.discovered"][0]
        assert event.data["discovered_from"] == page_url

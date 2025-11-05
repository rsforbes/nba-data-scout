"""Unit tests for URLClassifier.

Tests are organized by feature:
- TestURLClassifierInterface: Basic interface and setup
- TestURLClassifierConfigLoading: Configuration file loading
- TestURLClassifierAPIClassification: API URL classification
- TestURLClassifierCDNClassification: CDN URL classification
- TestURLClassifierIgnoreRules: URL ignore rules
- TestURLClassifierEventPublishing: Event publishing behavior
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from tests.fakes.fake_event_log import FakeEventLog


class TestURLClassifierInterface:
    """Test URLClassifier interface and setup."""

    def test_can_be_instantiated(self):
        """URLClassifier can be instantiated with event_log."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        classifier = URLClassifier(log)
        assert classifier is not None

    def test_subscribes_to_link_discovered(self):
        """URLClassifier subscribes to link.discovered events."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        assert "link.discovered" in log.subscribers
        assert len(log.subscribers["link.discovered"]) >= 1

    def test_stores_event_log_reference(self):
        """URLClassifier stores reference to event log."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        classifier = URLClassifier(log)
        assert classifier.log is log


class TestURLClassifierConfigLoading:
    """Test configuration file loading."""

    def test_loads_default_config_from_package(self):
        """Loads default config/url_classification.yaml from package."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        classifier = URLClassifier(log)

        # Should have loaded api, cdn, ignore categories
        assert "api" in classifier.config
        assert "cdn" in classifier.config
        assert "ignore" in classifier.config

    def test_can_load_custom_config_file(self):
        """Can load custom configuration file."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()

        # Create custom config
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "custom.yaml"
            config_path.write_text(
                """
api:
  domains:
    - "custom-api.example.com"
"""
            )

            classifier = URLClassifier(log, config_path=str(config_path))
            assert "custom-api.example.com" in classifier.config["api"]["domains"]

    def test_validates_config_structure(self):
        """Validates configuration has required structure."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        classifier = URLClassifier(log)

        # API section should have domains and patterns
        assert "domains" in classifier.config["api"]
        assert "patterns" in classifier.config["api"]


class TestURLClassifierAPIClassification:
    """Test API URL classification."""

    def test_classifies_api_domain(self):
        """Classifies URLs from known API domains."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        # Publish link.discovered event
        log.append(
            "link.discovered",
            {
                "url": "https://stats.nba.com/stats/playergamelog",
                "source": "js_fetch",
                "discovered_from": "https://www.nba.com",
            },
        )

        # Should publish api.discovered
        events = [e for e in log.events if e.event_type == "api.discovered"]
        assert len(events) == 1
        assert events[0].data["url"] == "https://stats.nba.com/stats/playergamelog"
        assert events[0].data["category"] == "api"

    def test_classifies_api_path(self):
        """Classifies URLs with API paths."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://www.nba.com/api/v1/games",
                "source": "js_api_path",
                "discovered_from": "https://www.nba.com",
            },
        )

        events = [e for e in log.events if e.event_type == "api.discovered"]
        assert len(events) == 1
        assert "/api/v1/games" in events[0].data["url"]

    def test_classifies_json_extension(self):
        """Classifies URLs with .json extension."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://cdn.nba.com/static/scoreboard.json",
                "source": "js_absolute",
                "discovered_from": "https://www.nba.com",
            },
        )

        events = [e for e in log.events if e.event_type == "api.discovered"]
        assert len(events) == 1
        assert events[0].data["url"].endswith(".json")


class TestURLClassifierCDNClassification:
    """Test CDN URL classification."""

    def test_classifies_cdn_domain(self):
        """Classifies URLs from CDN domains."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://cdn.nba.com/teams/logos/BOS.png",
                "source": "html_img",
                "discovered_from": "https://www.nba.com",
            },
        )

        events = [e for e in log.events if e.event_type == "cdn.discovered"]
        assert len(events) == 1
        assert events[0].data["category"] == "cdn"

    def test_classifies_image_extension(self):
        """Classifies image URLs as CDN."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://www.nba.com/images/player.jpg",
                "source": "html_img",
                "discovered_from": "https://www.nba.com",
            },
        )

        events = [e for e in log.events if e.event_type == "cdn.discovered"]
        assert len(events) == 1

    def test_classifies_media_extensions(self):
        """Classifies media files (mp4, webp) as CDN."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        # Test .mp4
        log.append(
            "link.discovered",
            {
                "url": "https://videos.nba.com/highlight.mp4",
                "source": "js_absolute",
                "discovered_from": "https://www.nba.com",
            },
        )

        events = [e for e in log.events if e.event_type == "cdn.discovered"]
        assert len(events) == 1


class TestURLClassifierIgnoreRules:
    """Test URL ignore rules."""

    def test_ignores_social_media_urls(self):
        """Ignores URLs from social media domains."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        # YouTube URL
        log.append(
            "link.discovered",
            {
                "url": "https://www.youtube.com/user/NBA",
                "source": "html_link",
                "discovered_from": "https://www.nba.com",
            },
        )

        # Should NOT publish api.discovered or cdn.discovered
        api_events = [e for e in log.events if e.event_type == "api.discovered"]
        cdn_events = [e for e in log.events if e.event_type == "cdn.discovered"]
        assert len(api_events) == 0
        assert len(cdn_events) == 0

    def test_ignores_facebook_urls(self):
        """Ignores Facebook URLs."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://www.facebook.com/nba",
                "source": "html_link",
                "discovered_from": "https://www.nba.com",
            },
        )

        api_events = [e for e in log.events if e.event_type == "api.discovered"]
        cdn_events = [e for e in log.events if e.event_type == "cdn.discovered"]
        assert len(api_events) == 0
        assert len(cdn_events) == 0


class TestURLClassifierEventPublishing:
    """Test event publishing behavior."""

    def test_publishes_api_discovered_events(self):
        """Publishes api.discovered events for API URLs."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://stats.nba.com/stats/test",
                "source": "js_fetch",
                "discovered_from": "https://www.nba.com",
            },
        )

        events = [e for e in log.events if e.event_type == "api.discovered"]
        assert len(events) == 1

    def test_api_event_contains_required_fields(self):
        """api.discovered events contain required fields."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://api.nba.com/v1/test",
                "source": "js_fetch",
                "discovered_from": "https://www.nba.com/game/123",
            },
        )

        event = [e for e in log.events if e.event_type == "api.discovered"][0]
        assert "url" in event.data
        assert "category" in event.data
        assert "source" in event.data
        assert "discovered_from" in event.data

    def test_preserves_source_metadata(self):
        """Preserves source metadata from link.discovered event."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://api.nba.com/test",
                "source": "js_fetch",
                "discovered_from": "https://www.nba.com/game/123",
            },
        )

        event = [e for e in log.events if e.event_type == "api.discovered"][0]
        assert event.data["source"] == "js_fetch"
        assert event.data["discovered_from"] == "https://www.nba.com/game/123"

    def test_publishes_cdn_discovered_events(self):
        """Publishes cdn.discovered events for CDN URLs."""
        from nba_data_scout.filtering.url_classifier import URLClassifier

        log = FakeEventLog()
        _ = URLClassifier(log)

        log.append(
            "link.discovered",
            {
                "url": "https://cdn.nba.com/image.png",
                "source": "html_img",
                "discovered_from": "https://www.nba.com",
            },
        )

        events = [e for e in log.events if e.event_type == "cdn.discovered"]
        assert len(events) == 1
        assert events[0].data["category"] == "cdn"

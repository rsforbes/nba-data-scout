"""Unit tests for Scout orchestrator.

Tests are organized by feature:
- TestScoutConfig: Configuration validation
- TestScoutInterface: Basic interface and setup
- TestScoutComponentWiring: Component initialization
- TestScoutDiscovery: Discovery workflow
- TestScoutLinkFollowing: Link following with depth tracking
- TestScoutRateLimiting: Rate limiting between requests
- TestScoutConcurrentRequests: Concurrent request limiting
"""

# pylint: disable=too-many-lines

import os
from tempfile import TemporaryDirectory

import pytest

from nba_data_scout.config import ScoutConfig


@pytest.fixture(autouse=True)
def clean_env_vars():
    """Clean up SCOUT_* environment variables before each test."""
    # Store original values
    original_env = {}
    scout_vars = [k for k in os.environ if k.startswith("SCOUT_")]
    for key in scout_vars:
        original_env[key] = os.environ[key]
        del os.environ[key]

    yield

    # Restore original values
    for key in scout_vars:
        if key in original_env:
            os.environ[key] = original_env[key]
        elif key in os.environ:
            del os.environ[key]


@pytest.fixture
def minimal_config():
    """Provide minimal valid ScoutConfig for tests."""

    return ScoutConfig(
        max_depth=0,
        follow_links=False,
        rate_limit_delay=0.0,  # No delay for tests
        max_concurrent_requests=5,
        output_dir="./test_output",
        event_log_path="events.jsonl",
        blob_store_path="blobs",
        engine="playwright",
        inspectors=["html_link", "javascript_link", "next_data"],
        enable_processor=True,
        processor_config="config/url_processor.yaml",
        enable_classifier=True,
        registry=ScoutConfig.from_file().registry,
    )


def create_test_config(**overrides):
    """Create a test config with defaults and optional overrides."""

    defaults = {
        "max_depth": 0,
        "follow_links": False,
        "rate_limit_delay": 0.0,  # No delay for tests
        "max_concurrent_requests": 5,
        "output_dir": "./test_output",
        "event_log_path": "events.jsonl",
        "blob_store_path": "blobs",
        "engine": "playwright",
        "inspectors": ["html_link", "javascript_link", "next_data"],
        "enable_processor": True,
        "processor_config": "config/url_processor.yaml",
        "enable_classifier": True,
        "registry": ScoutConfig.from_file().registry,
    }
    defaults.update(overrides)
    return ScoutConfig(**defaults)


class TestScoutConfig:
    """Test ScoutConfig validation."""

    def test_default_config_from_file(self):
        """ScoutConfig.from_file() loads defaults from YAML."""

        config = ScoutConfig.from_file()
        assert config.max_depth == 0
        assert config.follow_links is False
        assert config.output_dir == "./scout_output"
        assert config.engine == "playwright"
        assert "html_link" in config.inspectors
        assert "javascript_link" in config.inspectors
        assert "next_data" in config.inspectors

    def test_custom_config(self):
        """ScoutConfig accepts custom values for all fields."""

        config = create_test_config(
            max_depth=2,
            follow_links=True,
            output_dir="/tmp/test",
            event_log_path="events.jsonl",
            blob_store_path="blobs",
            engine="playwright",
            inspectors=["html_link"],
            enable_processor=True,
            processor_config="config/url_processor.yaml",
            enable_classifier=False,
            registry={"engines": {"playwright": "playwright_engine.PlaywrightEngine"}},
        )
        assert config.max_depth == 2
        assert config.follow_links is True
        assert config.output_dir == "/tmp/test"
        assert config.inspectors == ["html_link"]
        assert config.enable_classifier is False

    def test_validates_max_depth(self):
        """ScoutConfig validates max_depth >= 0."""

        with pytest.raises(ValueError, match="max_depth must be >= 0"):
            ScoutConfig(
                max_depth=-1,
                follow_links=False,
                rate_limit_delay=0.0,
                max_concurrent_requests=5,
                output_dir="/tmp/test",
                event_log_path="events.jsonl",
                blob_store_path="blobs",
                engine="playwright",
                inspectors=["html_link"],
                enable_processor=True,
                processor_config="config/url_processor.yaml",
                enable_classifier=True,
                registry={
                    "engines": {"playwright": "playwright_engine.PlaywrightEngine"}
                },
            )

    def test_validates_invalid_engine(self):
        """ScoutConfig validates engine name."""

        with pytest.raises(ValueError, match="engine must be one of"):
            ScoutConfig(
                max_depth=0,
                follow_links=False,
                rate_limit_delay=0.0,
                max_concurrent_requests=5,
                output_dir="/tmp/test",
                event_log_path="events.jsonl",
                blob_store_path="blobs",
                engine="invalid",
                inspectors=["html_link"],
                enable_processor=True,
                processor_config="config/url_processor.yaml",
                enable_classifier=True,
                registry={
                    "engines": {"playwright": "playwright_engine.PlaywrightEngine"}
                },
            )

    def test_validates_invalid_inspector(self):
        """ScoutConfig validates inspector names."""

        with pytest.raises(ValueError, match="inspector must be one of"):
            ScoutConfig(
                max_depth=0,
                follow_links=False,
                rate_limit_delay=0.0,
                max_concurrent_requests=5,
                output_dir="/tmp/test",
                event_log_path="events.jsonl",
                blob_store_path="blobs",
                engine="playwright",
                inspectors=["invalid"],
                enable_processor=True,
                processor_config="config/url_processor.yaml",
                enable_classifier=True,
                registry={
                    "engines": {"playwright": "playwright_engine.PlaywrightEngine"},
                    "inspectors": {"html_link": "html_url_inspector.HTMLURLInspector"},
                },
            )


class TestScoutInterface:
    """Test Scout interface and setup."""

    def test_can_be_instantiated(self):
        """Scout can be instantiated with seed URLs."""
        from nba_data_scout.scout import Scout

        scout = Scout(seed_urls=["https://www.nba.com"])
        assert scout is not None

    def test_accepts_config(self, minimal_config):
        """Scout accepts optional config."""
        from nba_data_scout.scout import Scout

        minimal_config.max_depth = 1
        scout = Scout(seed_urls=["https://www.nba.com"], config=minimal_config)
        assert scout.config.max_depth == 1

    def test_creates_default_config_if_none(self):
        """Scout creates default config if none provided."""
        from nba_data_scout.scout import Scout

        scout = Scout(seed_urls=["https://www.nba.com"])
        assert scout.config is not None
        assert scout.config.max_depth == 0

    def test_stores_seed_urls(self):
        """Scout stores seed URLs."""
        from nba_data_scout.scout import Scout

        seed_urls = ["https://www.nba.com", "https://stats.nba.com"]
        scout = Scout(seed_urls=seed_urls)
        assert scout.seed_urls == seed_urls


class TestScoutComponentWiring:
    """Test Scout component initialization."""

    def test_creates_event_log(self):
        """Scout creates event log."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.event_log is not None

    def test_creates_blob_store(self):
        """Scout creates blob store."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.blob_store is not None

    def test_creates_playwright_engine(self):
        """Scout creates PlaywrightEngine."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.engine is not None

    def test_creates_inspectors(self):
        """Scout creates all inspectors."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            # Should have HTML, JavaScript, NextData inspectors
            assert len(scout.inspectors) == 3

    def test_creates_url_classifier(self):
        """Scout creates URLClassifier when enabled."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir, enable_classifier=True)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.url_classifier is not None

    def test_can_disable_url_classifier(self):
        """Scout can disable URLClassifier via config."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir, enable_classifier=False)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.url_classifier is None

    def test_can_select_specific_inspectors(self):
        """Scout creates only specified inspectors."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            # Only HTML inspector
            config = create_test_config(output_dir=tmpdir, inspectors=["html_link"])
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert len(scout.inspectors) == 1

    def test_dynamic_engine_selection(self):
        """Scout dynamically selects engine from config."""
        from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir, engine="playwright")
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert isinstance(scout.engine, PlaywrightEngine)

    def test_loads_from_config_path(self):
        """Scout loads configuration from config_path."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from pathlib import Path

            # Create config file
            config_file = Path(tmpdir) / "custom_config.yaml"
            config_file.write_text(
                """
discovery:
  max_depth: 5

storage:
  output_dir: "/tmp/custom_config"
"""
            )

            scout = Scout(
                seed_urls=["https://www.nba.com"], config_path=str(config_file)
            )

            assert scout.config.max_depth == 5

    def test_loads_from_env_path(self):
        """Scout loads configuration from env_path."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from pathlib import Path

            # Create .env file
            env_file = Path(tmpdir) / "custom.env"
            env_file.write_text("SCOUT_MAX_DEPTH=8\nSCOUT_OUTPUT_DIR=/tmp/env_config")

            scout = Scout(seed_urls=["https://www.nba.com"], env_path=str(env_file))

            assert scout.config.max_depth == 8

    def test_config_instance_takes_precedence(self):
        """Scout prefers direct config instance over file paths."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from pathlib import Path

            # Create config file
            config_file = Path(tmpdir) / "config.yaml"
            config_file.write_text(
                """
discovery:
  max_depth: 5

storage:
  output_dir: "/tmp/file_config"
"""
            )

            # Direct config instance should win
            config_instance = create_test_config(max_depth=10, output_dir=tmpdir)
            scout = Scout(
                seed_urls=["https://www.nba.com"],
                config=config_instance,
                config_path=str(config_file),
            )

            # Should use config instance, not file
            assert scout.config.max_depth == 10

    def test_loads_from_default_paths_when_available(self, monkeypatch):
        """Scout loads from default paths when no args provided."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from pathlib import Path

            monkeypatch.chdir(tmpdir)

            # Create default config file
            config_dir = Path(tmpdir) / "config"
            config_dir.mkdir()
            config_file = config_dir / "scout_config.yaml"
            config_file.write_text(
                """
registry:
  engines:
    playwright: "playwright_engine.PlaywrightEngine"
  inspectors:
    html_link: "html_url_inspector.HTMLURLInspector"
    javascript_link: "javascript_link_inspector.JavascriptLinkInspector"
    next_data: "next_data_inspector.NextDataInspector"

discovery:
  max_depth: 3

filtering:
  enable_processor: false
  enable_classifier: false

storage:
  output_dir: "/tmp/default_config"
"""
            )

            scout = Scout(seed_urls=["https://www.nba.com"])

            # Should load from default path
            assert scout.config.max_depth == 3


class TestScoutDiscovery:
    """Test Scout discovery workflow."""

    @pytest.mark.asyncio
    async def test_discover_is_async(self):
        """Scout.discover() is async."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir, max_depth=0)
            scout = Scout(seed_urls=["https://example.com"], config=config)

            # Should be awaitable
            result = scout.discover()
            assert hasattr(result, "__await__")

    @pytest.mark.asyncio
    async def test_discover_crawls_seed_urls(self):
        """Scout.discover() crawls seed URLs."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir, max_depth=0)
            scout = Scout(seed_urls=["https://example.com"], config=config)

            await scout.discover()

            # Should have dom.loaded events for seed URL
            events = list(scout.event_log.replay(["dom.loaded"]))
            assert len(events) >= 1

    @pytest.mark.asyncio
    async def test_discover_respects_max_depth_zero(self):
        """Scout.discover() respects max_depth=0 (seed URLs only)."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(
                output_dir=tmpdir, max_depth=0, follow_links=False
            )
            scout = Scout(seed_urls=["https://example.com"], config=config)

            await scout.discover()

            # Should only crawl seed URL, not follow links
            crawl_events = list(scout.event_log.replay(["crawl.started"]))
            assert len(crawl_events) == 1

    def test_close_method(self):
        """Scout has close() method to cleanup resources."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:

            config = create_test_config(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            # Should have close() method
            assert hasattr(scout, "close")
            scout.close()


class TestScoutLinkFollowing:
    """Test Scout link following behavior."""

    @pytest.mark.asyncio
    async def test_follow_links_false_only_crawls_seeds(self):
        """Scout with follow_links=False only crawls seed URLs."""
        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            # Configure Scout with follow_links=False
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=False,
                max_depth=5,  # Should be ignored when follow_links=False
                enable_processor=False,
                enable_classifier=False,
            )

            # Create Scout
            scout = Scout(seed_urls=["https://example.com"], config=config)

            # Replace engine with fake that simulates discovering links
            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                ]
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            # Discover
            await scout.discover()

            # Should only crawl seed URL
            assert len(fake_engine.discovered_urls) == 1
            assert fake_engine.discovered_urls[0] == "https://example.com"

            scout.close()

    @pytest.mark.asyncio
    async def test_follow_links_true_max_depth_0_only_crawls_seeds(self):
        """Scout with follow_links=True but max_depth=0 only crawls seeds."""
        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=0,  # Only seeds
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                ]
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            await scout.discover()

            # Should only crawl seed (depth 0)
            assert len(fake_engine.discovered_urls) == 1
            assert fake_engine.discovered_urls[0] == "https://example.com"

            scout.close()

    @pytest.mark.asyncio
    async def test_follow_links_true_max_depth_1_crawls_one_level(self):
        """Scout with max_depth=1 crawls seed + discovered links."""
        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=1,
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            # Setup URL hierarchy
            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                ],
                "https://example.com/page1": [
                    "https://example.com/page1/deep"  # Depth 2 - should NOT crawl
                ],
                "https://example.com/page2": [
                    "https://example.com/page2/deep"  # Depth 2 - should NOT crawl
                ],
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            # Wire up HTML inspector to discover links
            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            await scout.discover()

            # Should crawl: seed (depth 0) + 2 pages (depth 1) = 3 total
            assert len(fake_engine.discovered_urls) == 3
            assert "https://example.com" in fake_engine.discovered_urls
            assert "https://example.com/page1" in fake_engine.discovered_urls
            assert "https://example.com/page2" in fake_engine.discovered_urls

            # Should NOT crawl depth 2
            assert "https://example.com/page1/deep" not in fake_engine.discovered_urls
            assert "https://example.com/page2/deep" not in fake_engine.discovered_urls

            scout.close()

    @pytest.mark.asyncio
    async def test_follow_links_true_max_depth_2_crawls_two_levels(self):
        """Scout with max_depth=2 crawls seed + 2 levels of links."""
        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=2,
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            url_map = {
                "https://example.com": ["https://example.com/page1"],
                "https://example.com/page1": ["https://example.com/page1/deep"],
                "https://example.com/page1/deep": [
                    # Depth 3 - should NOT crawl
                    "https://example.com/page1/deep/deeper"
                ],
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            await scout.discover()

            # Should crawl: seed (0) + page1 (1) + deep (2) = 3 total
            assert len(fake_engine.discovered_urls) == 3
            assert "https://example.com" in fake_engine.discovered_urls
            assert "https://example.com/page1" in fake_engine.discovered_urls
            assert "https://example.com/page1/deep" in fake_engine.discovered_urls

            # Should NOT crawl depth 3
            assert (
                "https://example.com/page1/deep/deeper"
                not in fake_engine.discovered_urls
            )

            scout.close()

    @pytest.mark.asyncio
    async def test_tracks_url_depths_correctly(self):
        """Scout tracks URL depths correctly."""
        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=2,
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            url_map = {
                "https://example.com": ["https://example.com/page1"],
                "https://example.com/page1": ["https://example.com/page1/deep"],
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            await scout.discover()

            # Check depths
            assert scout.crawl_state.url_depths["https://example.com"] == 0
            assert scout.crawl_state.url_depths["https://example.com/page1"] == 1
            assert scout.crawl_state.url_depths["https://example.com/page1/deep"] == 2

            scout.close()

    @pytest.mark.asyncio
    async def test_multiple_seed_urls_all_depth_zero(self):
        """Scout treats all seed URLs as depth 0."""
        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=0,
                enable_processor=False,
                enable_classifier=False,
            )

            # Multiple seed URLs
            scout = Scout(
                seed_urls=[
                    "https://example.com",
                    "https://other.com",
                ],
                config=config,
            )

            url_map = {
                "https://example.com": ["https://example.com/page1"],
                "https://other.com": ["https://other.com/page1"],
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            await scout.discover()

            # Both seeds should be crawled at depth 0
            assert len(fake_engine.discovered_urls) == 2
            assert "https://example.com" in fake_engine.discovered_urls
            assert "https://other.com" in fake_engine.discovered_urls

            # Both should be depth 0
            assert scout.crawl_state.url_depths["https://example.com"] == 0
            assert scout.crawl_state.url_depths["https://other.com"] == 0

            scout.close()


class TestScoutRateLimiting:
    """Test Scout rate limiting behavior."""

    @pytest.mark.asyncio
    async def test_rate_limit_delay_zero_no_delay(self):
        """Scout with rate_limit_delay=0 has no delay between requests."""
        import time

        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=1,
                rate_limit_delay=0.0,  # No delay
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            # Create fake engine with links
            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                ]
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            # Measure time
            start_time = time.time()
            await scout.discover()
            elapsed_time = time.time() - start_time

            # Should crawl 3 URLs (1 seed + 2 links) with no delay
            assert len(fake_engine.discovered_urls) == 3

            # With no delay, should complete very quickly (< 0.5 seconds)
            assert elapsed_time < 0.5

            scout.close()

    @pytest.mark.asyncio
    async def test_rate_limit_delay_respected(self):
        """Scout with rate_limit_delay > 0 delays between requests."""
        import time

        from nba_data_scout.scout import Scout
        from tests.fakes.fake_engine import FakeEngine

        with TemporaryDirectory() as tmpdir:
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=1,
                rate_limit_delay=0.1,  # 100ms delay
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            # Create fake engine with 2 links
            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                ]
            }
            fake_engine = FakeEngine(scout.event_log, scout.blob_store, url_map)
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            # Measure time
            start_time = time.time()
            await scout.discover()
            elapsed_time = time.time() - start_time

            # Should crawl 3 URLs (1 seed + 2 links)
            assert len(fake_engine.discovered_urls) == 3

            # With 0.1s delay, 3 URLs should take at least 0.2 seconds
            # (delay between request 1->2 and 2->3)
            assert elapsed_time >= 0.2

            scout.close()


class TestScoutConcurrentRequests:
    """Test Scout concurrent request limiting."""

    @pytest.mark.asyncio
    async def test_respects_max_concurrent_requests(self):
        """Scout limits concurrent requests to max_concurrent_requests."""
        import asyncio

        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            # Create config with max_concurrent_requests=2
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=1,
                rate_limit_delay=0.0,  # No rate limiting delay
                max_concurrent_requests=2,  # Limit to 2 concurrent requests
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            # Create URL map with 1 seed + 4 discovered links
            from tests.fakes.fake_engine import FakeEngine

            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                    "https://example.com/page3",
                    "https://example.com/page4",
                ]
            }

            # Track concurrent requests
            concurrent_count = 0
            max_concurrent = 0
            lock = asyncio.Lock()

            class ConcurrencyTrackingEngine(FakeEngine):
                """FakeEngine that tracks concurrent requests."""

                async def discover(self, url: str) -> None:
                    """Track concurrent requests during discovery."""
                    nonlocal concurrent_count, max_concurrent

                    # Increment concurrent count
                    async with lock:
                        concurrent_count += 1
                        max_concurrent = max(max_concurrent, concurrent_count)

                    # Simulate I/O delay
                    await asyncio.sleep(0.1)

                    # Call parent discover
                    await super().discover(url)

                    # Decrement concurrent count
                    async with lock:
                        concurrent_count -= 1

            fake_engine = ConcurrencyTrackingEngine(
                scout.event_log, scout.blob_store, url_map
            )
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            # Run discovery
            await scout.discover()

            # Should have crawled all 5 URLs
            assert len(fake_engine.discovered_urls) == 5

            # Max concurrent should not exceed configured limit
            assert (
                max_concurrent <= 2
            ), f"Expected max 2 concurrent, got {max_concurrent}"

            scout.close()

    @pytest.mark.asyncio
    async def test_max_concurrent_requests_one_runs_sequentially(self):
        """Scout with max_concurrent_requests=1 runs sequentially."""
        import asyncio

        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            # Create config with max_concurrent_requests=1
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=1,
                rate_limit_delay=0.0,
                max_concurrent_requests=1,  # Force sequential
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            from tests.fakes.fake_engine import FakeEngine

            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                ]
            }

            # Track concurrent requests
            concurrent_count = 0
            max_concurrent = 0
            lock = asyncio.Lock()

            class ConcurrencyTrackingEngine(FakeEngine):
                """FakeEngine that tracks concurrent requests."""

                async def discover(self, url: str) -> None:
                    """Track concurrent requests during discovery."""
                    nonlocal concurrent_count, max_concurrent

                    async with lock:
                        concurrent_count += 1
                        max_concurrent = max(max_concurrent, concurrent_count)

                    await asyncio.sleep(0.05)
                    await super().discover(url)

                    async with lock:
                        concurrent_count -= 1

            fake_engine = ConcurrencyTrackingEngine(
                scout.event_log, scout.blob_store, url_map
            )
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            await scout.discover()

            # Should have crawled all 3 URLs
            assert len(fake_engine.discovered_urls) == 3

            # With max_concurrent_requests=1, should never exceed 1
            assert (
                max_concurrent == 1
            ), f"Expected max 1 concurrent, got {max_concurrent}"

            scout.close()

    @pytest.mark.asyncio
    async def test_uses_concurrency_when_limit_allows(self):
        """Scout uses concurrent requests when max_concurrent_requests > 1."""
        import asyncio
        import time

        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            # Create config with max_concurrent_requests=3
            config = create_test_config(
                output_dir=tmpdir,
                follow_links=True,
                max_depth=1,
                rate_limit_delay=0.0,  # No rate limiting delay
                max_concurrent_requests=3,  # Allow up to 3 concurrent
                enable_processor=False,
                enable_classifier=False,
            )

            scout = Scout(seed_urls=["https://example.com"], config=config)

            from tests.fakes.fake_engine import FakeEngine

            url_map = {
                "https://example.com": [
                    "https://example.com/page1",
                    "https://example.com/page2",
                    "https://example.com/page3",
                    "https://example.com/page4",
                ]
            }

            # Track concurrent requests
            concurrent_count = 0
            max_concurrent = 0
            lock = asyncio.Lock()

            class ConcurrencyTrackingEngine(FakeEngine):
                """FakeEngine that tracks concurrent requests."""

                async def discover(self, url: str) -> None:
                    """Track concurrent requests during discovery."""
                    nonlocal concurrent_count, max_concurrent

                    async with lock:
                        concurrent_count += 1
                        max_concurrent = max(max_concurrent, concurrent_count)

                    # Simulate I/O delay (100ms)
                    await asyncio.sleep(0.1)
                    await super().discover(url)

                    async with lock:
                        concurrent_count -= 1

            fake_engine = ConcurrencyTrackingEngine(
                scout.event_log, scout.blob_store, url_map
            )
            scout.engine = fake_engine

            from nba_data_scout.inspection.html_url_inspector import HTMLURLInspector

            _ = HTMLURLInspector(scout.event_log, scout.blob_store)

            # Measure time
            start_time = time.time()
            await scout.discover()
            elapsed_time = time.time() - start_time

            # Should have crawled all 5 URLs
            assert len(fake_engine.discovered_urls) == 5

            # Should actually use concurrency (max_concurrent > 1)
            assert (
                max_concurrent > 1
            ), f"Expected concurrent execution, but max concurrent was {max_concurrent}"

            # With 5 URLs @ 100ms each and max_concurrent=3:
            # Sequential: 5 * 0.1 = 0.5 seconds
            # Concurrent: ceiling(5/3) batches * 0.1 = 0.2 seconds
            # Should be faster than sequential
            assert elapsed_time < 0.4, (
                f"Expected concurrent speedup, took {elapsed_time}s "
                "(>0.4s suggests sequential)"
            )

            scout.close()

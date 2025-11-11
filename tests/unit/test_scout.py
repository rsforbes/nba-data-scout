"""Unit tests for Scout orchestrator.

Tests are organized by feature:
- TestScoutConfig: Configuration validation
- TestScoutInterface: Basic interface and setup
- TestScoutComponentWiring: Component initialization
- TestScoutDiscovery: Discovery workflow
"""

import os
from tempfile import TemporaryDirectory

import pytest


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


class TestScoutConfig:
    """Test ScoutConfig validation."""

    def test_default_config(self):
        """ScoutConfig has sensible defaults."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig()
        assert config.max_depth == 0
        assert config.follow_links is False
        assert config.output_dir is not None

    def test_custom_config(self):
        """ScoutConfig accepts custom values."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig(max_depth=2, follow_links=True, output_dir="/tmp/test")
        assert config.max_depth == 2
        assert config.follow_links is True
        assert config.output_dir == "/tmp/test"

    def test_validates_max_depth(self):
        """ScoutConfig validates max_depth >= 0."""
        from nba_data_scout.config import ScoutConfig

        with pytest.raises(ValueError, match="max_depth must be >= 0"):
            ScoutConfig(max_depth=-1)

    def test_default_engine_is_playwright(self):
        """ScoutConfig defaults to playwright engine."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig()
        assert config.engine == "playwright"

    def test_default_inspectors(self):
        """ScoutConfig defaults to all inspectors enabled."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig()
        assert "html_link" in config.inspectors
        assert "javascript_link" in config.inspectors
        assert "next_data" in config.inspectors

    def test_custom_inspectors(self):
        """ScoutConfig accepts custom inspector list."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig(inspectors=["html_link"])
        assert config.inspectors == ["html_link"]

    def test_validates_invalid_engine(self):
        """ScoutConfig validates engine name."""
        from nba_data_scout.config import ScoutConfig

        with pytest.raises(ValueError, match="engine must be one of"):
            ScoutConfig(engine="invalid")

    def test_validates_invalid_inspector(self):
        """ScoutConfig validates inspector names."""
        from nba_data_scout.config import ScoutConfig

        with pytest.raises(ValueError, match="inspector must be one of"):
            ScoutConfig(inspectors=["invalid"])


class TestScoutInterface:
    """Test Scout interface and setup."""

    def test_can_be_instantiated(self):
        """Scout can be instantiated with seed URLs."""
        from nba_data_scout.scout import Scout

        scout = Scout(seed_urls=["https://www.nba.com"])
        assert scout is not None

    def test_accepts_config(self):
        """Scout accepts optional config."""
        from nba_data_scout.config import ScoutConfig
        from nba_data_scout.scout import Scout

        config = ScoutConfig(max_depth=1)
        scout = Scout(seed_urls=["https://www.nba.com"], config=config)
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
            config_obj = {"max_depth": 0, "output_dir": tmpdir}
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(**config_obj)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.event_log is not None

    def test_creates_blob_store(self):
        """Scout creates blob store."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.blob_store is not None

    def test_creates_playwright_engine(self):
        """Scout creates PlaywrightEngine."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.engine is not None

    def test_creates_inspectors(self):
        """Scout creates all inspectors."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            # Should have HTML, JavaScript, NextData inspectors
            assert len(scout.inspectors) == 3

    def test_creates_url_classifier(self):
        """Scout creates URLClassifier when enabled."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir, enable_classifier=True)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.url_classifier is not None

    def test_can_disable_url_classifier(self):
        """Scout can disable URLClassifier via config."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir, enable_classifier=False)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert scout.url_classifier is None

    def test_can_select_specific_inspectors(self):
        """Scout creates only specified inspectors."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            # Only HTML inspector
            config = ScoutConfig(output_dir=tmpdir, inspectors=["html_link"])
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            assert len(scout.inspectors) == 1

    def test_dynamic_engine_selection(self):
        """Scout dynamically selects engine from config."""
        from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir, engine="playwright")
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
        from nba_data_scout.config import ScoutConfig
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
            config_instance = ScoutConfig(max_depth=10, output_dir=tmpdir)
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
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir, max_depth=0)
            scout = Scout(seed_urls=["https://example.com"], config=config)

            # Should be awaitable
            result = scout.discover()
            assert hasattr(result, "__await__")

    @pytest.mark.asyncio
    async def test_discover_crawls_seed_urls(self):
        """Scout.discover() crawls seed URLs."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir, max_depth=0)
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
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir, max_depth=0, follow_links=False)
            scout = Scout(seed_urls=["https://example.com"], config=config)

            await scout.discover()

            # Should only crawl seed URL, not follow links
            crawl_events = list(scout.event_log.replay(["crawl.started"]))
            assert len(crawl_events) == 1

    def test_close_method(self):
        """Scout has close() method to cleanup resources."""
        from nba_data_scout.scout import Scout

        with TemporaryDirectory() as tmpdir:
            from nba_data_scout.config import ScoutConfig

            config = ScoutConfig(output_dir=tmpdir)
            scout = Scout(seed_urls=["https://www.nba.com"], config=config)

            # Should have close() method
            assert hasattr(scout, "close")
            scout.close()

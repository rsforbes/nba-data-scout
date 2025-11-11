"""Tests for URLFilter."""

import asyncio
from pathlib import Path

import pytest
import yaml

from nba_data_scout.event_log.inmemory_event_log import InMemoryEventLog
from nba_data_scout.filtering.url_filter import URLFilter


@pytest.fixture
def event_log():
    """Create an in-memory event log."""
    return InMemoryEventLog()


@pytest.fixture
def filter_config(tmp_path: Path) -> Path:
    """Create a temporary filter configuration file."""
    config = {
        "reject_patterns": [
            {"pattern": "facebook.com", "reason": "social_media"},
            {"pattern": "twitter.com", "reason": "social_media"},
            {"pattern": "instagram.com", "reason": "social_media"},
            {"pattern": "linkedin.com", "reason": "social_media"},
        ]
    }
    config_path = tmp_path / "url_filters.yaml"
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f)
    return config_path


@pytest.fixture
def url_filter(event_log, filter_config):
    """Create a URLFilter instance."""
    return URLFilter(event_log, str(filter_config))


class TestURLFilterInitialization:
    """Test URLFilter initialization and configuration loading."""

    def test_loads_configuration(self, url_filter):
        """URLFilter loads filter rules from YAML configuration."""
        assert len(url_filter.reject_patterns) == 4
        assert url_filter.reject_patterns[0]["pattern"] == "facebook.com"
        assert url_filter.reject_patterns[0]["reason"] == "social_media"

    def test_invalid_config_path_raises_error(self, event_log):
        """URLFilter raises error if config file doesn't exist."""
        with pytest.raises(FileNotFoundError):
            URLFilter(event_log, "/nonexistent/config.yaml")


class TestURLFilterFiltering:
    """Test URL filtering logic."""

    @pytest.mark.asyncio
    async def test_rejects_social_media_urls(self, event_log, url_filter):
        """URLFilter rejects social media URLs and publishes
        url.rejected."""
        url_filter.start()
        await asyncio.sleep(0.01)  # Let subscriber attach

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.facebook.com/nba",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)  # Let event process

        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 1
        assert rejected_events[0].data["url"] == "https://www.facebook.com/nba"
        assert rejected_events[0].data["reason"] == "social_media"
        assert rejected_events[0].data["pattern"] == "facebook.com"

    @pytest.mark.asyncio
    async def test_accepts_valid_urls(self, event_log, url_filter):
        """URLFilter accepts valid URLs and publishes url.accepted."""
        url_filter.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats/players",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        accepted_events = list(event_log.replay(["url.accepted"]))
        assert len(accepted_events) == 1
        assert accepted_events[0].data["url"] == "https://www.nba.com/stats/players"
        assert accepted_events[0].data["source_url"] == "https://www.nba.com"

    @pytest.mark.asyncio
    async def test_does_not_publish_rejected_as_accepted(self, event_log, url_filter):
        """URLFilter does not publish url.accepted for rejected URLs."""
        url_filter.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://twitter.com/nba",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        accepted_events = list(event_log.replay(["url.accepted"]))
        assert len(accepted_events) == 0


class TestURLFilterPatternMatching:
    """Test pattern matching behavior."""

    @pytest.mark.asyncio
    async def test_matches_pattern_anywhere_in_url(self, event_log, url_filter):
        """URLFilter matches patterns anywhere in the URL."""
        url_filter.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/redirect/instagram.com/nba",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 1
        assert rejected_events[0].data["reason"] == "social_media"

    @pytest.mark.asyncio
    async def test_case_insensitive_matching(self, event_log, url_filter):
        """URLFilter performs case-insensitive pattern matching."""
        url_filter.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.FACEBOOK.COM/nba",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 1

"""Tests for URLProcessor.

Tests are organized by feature area:
- TestURLProcessorInitialization: Setup and configuration loading
- TestURLProcessorDeduplication: Deduplication logic
- TestURLProcessorFiltering: URL filtering/rejection logic
- TestURLProcessorIntegration: Combined dedupe + filter behavior
"""

import asyncio
from pathlib import Path

import pytest
import yaml

from nba_data_scout.event_log.inmemory_event_log import InMemoryEventLog
from nba_data_scout.filtering.url_processor import URLProcessor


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
            {"pattern": "google-analytics.com", "reason": "tracking"},
        ]
    }
    config_path = tmp_path / "url_processor.yaml"
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f)
    return config_path


@pytest.fixture
def processor(event_log, filter_config):
    """Create a URLProcessor instance."""
    return URLProcessor(event_log, str(filter_config))


class TestURLProcessorInitialization:
    """Test URLProcessor initialization and configuration loading."""

    def test_can_be_instantiated(self, event_log, filter_config):
        """URLProcessor can be instantiated with event_log and config."""
        processor = URLProcessor(event_log, str(filter_config))
        assert processor is not None

    def test_loads_configuration(self, processor):
        """URLProcessor loads filter rules from YAML configuration."""
        assert len(processor.reject_patterns) == 4
        assert processor.reject_patterns[0]["pattern"] == "facebook.com"
        assert processor.reject_patterns[0]["reason"] == "social_media"

    def test_starts_with_empty_seen_urls(self, processor):
        """URLProcessor starts with no seen URLs."""
        assert len(processor.seen_urls) == 0

    def test_invalid_config_path_raises_error(self, event_log):
        """URLProcessor raises error if config file doesn't exist."""
        with pytest.raises(FileNotFoundError):
            URLProcessor(event_log, "/nonexistent/config.yaml")


class TestURLProcessorDeduplication:
    """Test URL deduplication logic."""

    @pytest.mark.asyncio
    async def test_accepts_first_occurrence(self, event_log, processor):
        """URLProcessor accepts first occurrence of a URL."""
        processor.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # URL should be marked as seen
        assert "https://www.nba.com/stats" in processor.seen_urls
        # Should publish url.accepted
        accepted_events = list(event_log.replay(["url.accepted"]))
        assert len(accepted_events) == 1
        # Should NOT publish duplicate
        duplicate_events = list(event_log.replay(["url.duplicate"]))
        assert len(duplicate_events) == 0

    @pytest.mark.asyncio
    async def test_rejects_duplicate_url(self, event_log, processor):
        """URLProcessor rejects duplicate URLs."""
        processor.start()
        await asyncio.sleep(0.01)

        # First occurrence
        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Duplicate occurrence
        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com/players",
            },
        )

        await asyncio.sleep(0.01)

        # Should publish one accepted and one duplicate
        accepted_events = list(event_log.replay(["url.accepted"]))
        assert len(accepted_events) == 1

        duplicate_events = list(event_log.replay(["url.duplicate"]))
        assert len(duplicate_events) == 1
        assert duplicate_events[0].data["url"] == "https://www.nba.com/stats"

    @pytest.mark.asyncio
    async def test_tracks_multiple_urls(self, event_log, processor):
        """URLProcessor tracks multiple distinct URLs."""
        processor.start()
        await asyncio.sleep(0.01)

        urls = [
            "https://www.nba.com/stats",
            "https://www.nba.com/players",
            "https://www.nba.com/teams",
        ]

        for url in urls:
            event_log.append(
                event_type="url.discovered",
                data={
                    "url": url,
                    "source": "html_a_tag",
                    "discovered_from": "https://www.nba.com",
                },
            )
            await asyncio.sleep(0.01)

        assert len(processor.seen_urls) == 3
        for url in urls:
            assert url in processor.seen_urls

    @pytest.mark.asyncio
    async def test_case_sensitive_urls(self, event_log, processor):
        """URLProcessor treats URLs as case-sensitive for deduplication."""
        processor.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/STATS",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Both should be accepted (different URLs)
        duplicate_events = list(event_log.replay(["url.duplicate"]))
        assert len(duplicate_events) == 0
        assert len(processor.seen_urls) == 2


class TestURLProcessorFiltering:
    """Test URL filtering logic."""

    @pytest.mark.asyncio
    async def test_rejects_social_media_urls(self, event_log, processor):
        """URLProcessor rejects social media URLs and publishes url.rejected."""
        processor.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.facebook.com/nba",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 1
        assert rejected_events[0].data["url"] == "https://www.facebook.com/nba"
        assert rejected_events[0].data["reason"] == "social_media"
        assert rejected_events[0].data["pattern"] == "facebook.com"

        # Should NOT publish url.accepted
        accepted_events = list(event_log.replay(["url.accepted"]))
        assert len(accepted_events) == 0

    @pytest.mark.asyncio
    async def test_accepts_valid_urls(self, event_log, processor):
        """URLProcessor accepts valid URLs and publishes url.accepted."""
        processor.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats/players",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        accepted_events = list(event_log.replay(["url.accepted"]))
        assert len(accepted_events) == 1
        assert accepted_events[0].data["url"] == "https://www.nba.com/stats/players"

    @pytest.mark.asyncio
    async def test_matches_pattern_anywhere_in_url(self, event_log, processor):
        """URLProcessor matches patterns anywhere in the URL."""
        processor.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/redirect/instagram.com/nba",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 1
        assert rejected_events[0].data["reason"] == "social_media"

    @pytest.mark.asyncio
    async def test_case_insensitive_pattern_matching(self, event_log, processor):
        """URLProcessor performs case-insensitive pattern matching."""
        processor.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.FACEBOOK.COM/nba",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 1


class TestURLProcessorIntegration:
    """Test combined deduplication + filtering behavior."""

    @pytest.mark.asyncio
    async def test_dedupe_before_filter(self, event_log, processor):
        """URLProcessor deduplicates before filtering (efficiency)."""
        processor.start()
        await asyncio.sleep(0.01)

        # First: Valid URL (accept and track)
        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Second: Same URL (duplicate before filter check)
        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com/players",
            },
        )

        await asyncio.sleep(0.01)

        # Should have 1 accepted, 1 duplicate, 0 rejected
        accepted_events = list(event_log.replay(["url.accepted"]))
        duplicate_events = list(event_log.replay(["url.duplicate"]))
        rejected_events = list(event_log.replay(["url.rejected"]))

        assert len(accepted_events) == 1
        assert len(duplicate_events) == 1
        assert len(rejected_events) == 0

    @pytest.mark.asyncio
    async def test_rejected_url_not_tracked(self, event_log, processor):
        """URLProcessor doesn't track rejected URLs in seen_urls."""
        processor.start()
        await asyncio.sleep(0.01)

        # Rejected URL
        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.facebook.com/nba",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Should be rejected, not in seen_urls
        assert "https://www.facebook.com/nba" not in processor.seen_urls

        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 1

    @pytest.mark.asyncio
    async def test_duplicate_rejected_url_rejected_each_time(
        self, event_log, processor
    ):
        """URLProcessor rejects same unwanted URL multiple times (not tracked)."""
        processor.start()
        await asyncio.sleep(0.01)

        # First: Rejected URL
        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.facebook.com/nba",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Second: Same rejected URL
        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.facebook.com/nba",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com/players",
            },
        )

        await asyncio.sleep(0.01)

        # Should have 2 rejected events (not deduplicated because not accepted)
        rejected_events = list(event_log.replay(["url.rejected"]))
        assert len(rejected_events) == 2

    @pytest.mark.asyncio
    async def test_event_data_preserved(self, event_log, processor):
        """URLProcessor preserves original event data in url.accepted."""
        processor.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.discovered",
            data={
                "url": "https://www.nba.com/stats",
                "source": "html_a_tag",
                "discovered_from": "https://www.nba.com",
                "extra_field": "preserved_value",
            },
        )

        await asyncio.sleep(0.01)

        accepted_events = list(event_log.replay(["url.accepted"]))
        assert len(accepted_events) == 1
        assert accepted_events[0].data["url"] == "https://www.nba.com/stats"
        assert accepted_events[0].data["source"] == "html_a_tag"
        assert accepted_events[0].data["discovered_from"] == "https://www.nba.com"
        assert accepted_events[0].data["extra_field"] == "preserved_value"

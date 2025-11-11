"""Tests for URLDeduplicator."""

import asyncio

import pytest

from nba_data_scout.event_log.inmemory_event_log import InMemoryEventLog
from nba_data_scout.filtering.url_deduplicator import URLDeduplicator


@pytest.fixture
def event_log():
    """Create an in-memory event log."""
    return InMemoryEventLog()


@pytest.fixture
def deduplicator(event_log):
    """Create a URLDeduplicator instance."""
    return URLDeduplicator(event_log)


class TestURLDeduplicatorInitialization:
    """Test URLDeduplicator initialization."""

    def test_can_be_instantiated(self, event_log):
        """URLDeduplicator can be instantiated with event_log."""
        deduplicator = URLDeduplicator(event_log)
        assert deduplicator is not None

    def test_starts_with_empty_seen_urls(self, deduplicator):
        """URLDeduplicator starts with no seen URLs."""
        assert len(deduplicator.seen_urls) == 0


class TestURLDeduplicatorFiltering:
    """Test URL deduplication logic."""

    @pytest.mark.asyncio
    async def test_accepts_first_occurrence(self, event_log, deduplicator):
        """URLDeduplicator tracks first occurrence of a URL."""
        deduplicator.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.accepted",
            data={
                "url": "https://www.nba.com/stats",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # URL should be marked as seen
        assert "https://www.nba.com/stats" in deduplicator.seen_urls
        # Should not publish duplicate
        duplicate_events = list(event_log.replay(["url.duplicate"]))
        assert len(duplicate_events) == 0

    @pytest.mark.asyncio
    async def test_rejects_duplicate_url(self, event_log, deduplicator):
        """URLDeduplicator rejects duplicate URLs."""
        deduplicator.start()
        await asyncio.sleep(0.01)

        # First occurrence
        event_log.append(
            event_type="url.accepted",
            data={
                "url": "https://www.nba.com/stats",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Duplicate occurrence
        event_log.append(
            event_type="url.accepted",
            data={
                "url": "https://www.nba.com/stats",
                "source_url": "https://www.nba.com/players",
            },
        )

        await asyncio.sleep(0.01)

        duplicate_events = list(event_log.replay(["url.duplicate"]))
        assert len(duplicate_events) == 1
        assert duplicate_events[0].data["url"] == "https://www.nba.com/stats"
        assert (
            duplicate_events[0].data["discovered_from"] == "https://www.nba.com/players"
        )

    @pytest.mark.asyncio
    async def test_only_publishes_duplicate_event(self, event_log, deduplicator):
        """URLDeduplicator only publishes url.duplicate for duplicates."""
        deduplicator.start()
        await asyncio.sleep(0.01)

        # First occurrence
        event_log.append(
            event_type="url.accepted",
            data={
                "url": "https://www.nba.com/stats",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Duplicate occurrence
        event_log.append(
            event_type="url.accepted",
            data={
                "url": "https://www.nba.com/stats",
                "source_url": "https://www.nba.com/players",
            },
        )

        await asyncio.sleep(0.01)

        accepted_events = list(event_log.replay(["url.accepted"]))
        # Should have 2: the 2 original inputs (no re-publishing)
        assert len(accepted_events) == 2

    @pytest.mark.asyncio
    async def test_tracks_multiple_urls(self, event_log, deduplicator):
        """URLDeduplicator tracks multiple distinct URLs."""
        deduplicator.start()
        await asyncio.sleep(0.01)

        urls = [
            "https://www.nba.com/stats",
            "https://www.nba.com/players",
            "https://www.nba.com/teams",
        ]

        for url in urls:
            event_log.append(
                event_type="url.accepted",
                data={
                    "url": url,
                    "source_url": "https://www.nba.com",
                },
            )
            await asyncio.sleep(0.01)

        assert len(deduplicator.seen_urls) == 3
        for url in urls:
            assert url in deduplicator.seen_urls


class TestURLDeduplicatorEdgeCases:
    """Test edge cases and URL normalization."""

    @pytest.mark.asyncio
    async def test_case_sensitive_urls(self, event_log, deduplicator):
        """URLDeduplicator treats URLs as case-sensitive."""
        deduplicator.start()
        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.accepted",
            data={
                "url": "https://www.nba.com/STATS",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        event_log.append(
            event_type="url.accepted",
            data={
                "url": "https://www.nba.com/stats",
                "source_url": "https://www.nba.com",
            },
        )

        await asyncio.sleep(0.01)

        # Both should be accepted (different URLs)
        duplicate_events = list(event_log.replay(["url.duplicate"]))
        assert len(duplicate_events) == 0
        assert len(deduplicator.seen_urls) == 2

from datetime import datetime, timezone

import pytest

from nba_data_scout.event_infrastructure.event import Event


def test_event_creation_with_all_fields():
    timestamp = datetime.now(timezone.utc)
    event = Event(
        timestamp=timestamp,
        event_type="crawl.started",
        data={"url": "https://nba.com", "engine": "playwright"},
    )

    assert event.timestamp == timestamp
    assert event.event_type == "crawl.started"
    assert event.data == {"url": "https://nba.com", "engine": "playwright"}


def test_event_is_immutable():
    """Events should be immutable (frozen dataclass)"""
    event = Event(
        timestamp=datetime.now(timezone.utc),
        event_type="crawl.started",
        data={"url": "https://nba.com"},
    )

    with pytest.raises(AttributeError):
        event.event_type = "crawl.completed"


def test_event_data_is_dict():
    event = Event(
        timestamp=datetime.now(timezone.utc),
        event_type="link.discovered",
        data={"url": "https://nba.com/stats", "source": "html_a_tag"},
    )

    assert isinstance(event.data, dict)
    assert event.data["url"] == "https://nba.com/stats"
    assert event.data["source"] == "html_a_tag"


def test_event_with_empty_data():
    """Events can have empty data dict"""
    event = Event(
        timestamp=datetime.now(timezone.utc), event_type="crawl.completed", data={}
    )

    assert event.data == {}

import json

from nba_data_scout.event_infrastructure.event_bus import EventBus
from nba_data_scout.event_infrastructure.event_log import EventLog


def test_event_log_export_to_jsonl(tmp_path):
    """Export events to JSONL format"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com", "engine": "playwright"})
    log.append("dom.loaded", {"url": "https://nba.com", "html_length": 5000})
    log.append("crawl.completed", {"url": "https://nba.com"})

    filepath = tmp_path / "events.jsonl"
    log.export(str(filepath))

    # Verify file was created
    assert filepath.exists()

    # Verify JSONL format (one JSON object per line)
    lines = filepath.read_text().strip().split("\n")
    assert len(lines) == 3

    # Parse each line as JSON
    events = [json.loads(line) for line in lines]

    # Verify first event
    assert events[0]["event_type"] == "crawl.started"
    assert events[0]["data"] == {"url": "https://nba.com", "engine": "playwright"}
    assert "timestamp" in events[0]

    # Verify second event
    assert events[1]["event_type"] == "dom.loaded"
    assert events[1]["data"]["html_length"] == 5000

    # Verify third event
    assert events[2]["event_type"] == "crawl.completed"


def test_event_log_export_empty_log(tmp_path):
    """Export empty log creates empty file"""
    bus = EventBus()
    log = EventLog(bus)
    filepath = tmp_path / "empty.jsonl"
    log.export(str(filepath))

    assert filepath.exists()
    assert filepath.read_text() == ""


def test_event_log_export_timestamp_format(tmp_path):
    """Timestamps are exported in ISO 8601 format"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})

    filepath = tmp_path / "events.jsonl"
    log.export(str(filepath))

    lines = filepath.read_text().strip().split("\n")
    event = json.loads(lines[0])

    # Verify timestamp is ISO 8601 string
    assert isinstance(event["timestamp"], str)
    # Should be parseable back to datetime
    from datetime import datetime

    datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))


def test_event_log_export_creates_parent_directories(tmp_path):
    """Export creates parent directories if they don't exist"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})

    # Use nested path
    filepath = tmp_path / "logs" / "discovery" / "events.jsonl"
    log.export(str(filepath))

    assert filepath.exists()
    assert filepath.parent.exists()

from datetime import datetime

from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_infrastructure.event_bus import EventBus
from nba_data_scout.event_infrastructure.event_log import EventLog


def test_event_log_initialization():
    """EventLog starts with empty event list"""
    bus = EventBus()
    log = EventLog(bus)
    events = list(log.replay())
    assert events == []


def test_event_log_append():
    """Can append events to the log"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})

    events = list(log.replay())
    assert len(events) == 1
    assert events[0].event_type == "crawl.started"
    assert events[0].data == {"url": "https://nba.com"}
    assert isinstance(events[0].timestamp, datetime)


def test_event_log_append_multiple():
    """Can append multiple events"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})
    log.append("dom.loaded", {"url": "https://nba.com", "html_length": 5000})
    log.append("crawl.completed", {"url": "https://nba.com"})

    events = list(log.replay())
    assert len(events) == 3
    assert events[0].event_type == "crawl.started"
    assert events[1].event_type == "dom.loaded"
    assert events[2].event_type == "crawl.completed"


def test_event_log_subscribe_and_notify():
    """Subscribers are notified when events are appended"""
    bus = EventBus()
    log = EventLog(bus)
    received_events: list[Event] = []

    def handler(event: Event):
        received_events.append(event)

    bus.subscribe("crawl.started", handler)
    log.append("crawl.started", {"url": "https://nba.com"})

    assert len(received_events) == 1
    assert received_events[0].event_type == "crawl.started"


def test_event_log_subscribe_only_notifies_matching_type():
    """Subscribers only receive events of subscribed type"""
    bus = EventBus()
    log = EventLog(bus)
    crawl_events: list[Event] = []
    dom_events: list[Event] = []

    bus.subscribe("crawl.started", lambda e: crawl_events.append(e))
    bus.subscribe("dom.loaded", lambda e: dom_events.append(e))

    log.append("crawl.started", {"url": "https://nba.com"})
    log.append("dom.loaded", {"url": "https://nba.com"})
    log.append("crawl.started", {"url": "https://nba.com/stats"})

    assert len(crawl_events) == 2
    assert len(dom_events) == 1


def test_event_log_multiple_subscribers_same_event():
    """Multiple subscribers can listen to the same event type"""
    bus = EventBus()
    log = EventLog(bus)
    subscriber1_events: list[Event] = []
    subscriber2_events: list[Event] = []

    bus.subscribe("crawl.started", lambda e: subscriber1_events.append(e))
    bus.subscribe("crawl.started", lambda e: subscriber2_events.append(e))

    log.append("crawl.started", {"url": "https://nba.com"})

    assert len(subscriber1_events) == 1
    assert len(subscriber2_events) == 1


def test_event_log_replay_all():
    """Replay returns all historical events"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})
    log.append("dom.loaded", {"url": "https://nba.com"})
    log.append("crawl.completed", {"url": "https://nba.com"})

    events = list(log.replay())
    assert len(events) == 3


def test_event_log_replay_filtered_by_type():
    """Replay can filter events by type"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})
    log.append("dom.loaded", {"url": "https://nba.com"})
    log.append("crawl.completed", {"url": "https://nba.com"})
    log.append("crawl.started", {"url": "https://nba.com/stats"})

    crawl_events = list(log.replay(event_types=["crawl.started"]))
    assert len(crawl_events) == 2
    assert all(e.event_type == "crawl.started" for e in crawl_events)


def test_event_log_replay_filtered_by_multiple_types():
    """Replay can filter by multiple event types"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})
    log.append("dom.loaded", {"url": "https://nba.com"})
    log.append("link.discovered", {"url": "https://nba.com/stats"})
    log.append("crawl.completed", {"url": "https://nba.com"})

    events = list(log.replay(event_types=["crawl.started", "crawl.completed"]))
    assert len(events) == 2
    assert events[0].event_type == "crawl.started"
    assert events[1].event_type == "crawl.completed"


def test_event_log_subscription_does_not_affect_replay():
    """Subscriptions are for future events, replay is for historical"""
    bus = EventBus()
    log = EventLog(bus)
    log.append("crawl.started", {"url": "https://nba.com"})

    # Subscribe after event was appended
    received: list[Event] = []
    bus.subscribe("crawl.started", lambda e: received.append(e))

    # Should not receive historical event
    assert len(received) == 0

    # But can replay it
    events = list(log.replay(event_types=["crawl.started"]))
    assert len(events) == 1

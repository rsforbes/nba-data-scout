from nba_data_scout.event_infrastructure.event import Event
from nba_data_scout.event_infrastructure.event_bus import EventBus


def test_event_bus_initialization():
    """EventBus starts with no subscribers"""
    bus = EventBus()
    # Should be able to create without error
    assert bus is not None


def test_event_bus_subscribe():
    """Can subscribe to event types"""
    bus = EventBus()
    received: list[Event] = []

    def handler(event: Event):
        received.append(event)

    bus.subscribe("crawl.started", handler)
    # Subscription recorded, will be tested when publishing


def test_event_bus_publish_notifies_subscribers():
    """Publishing an event notifies subscribers"""
    from datetime import datetime, timezone

    bus = EventBus()
    received: list[Event] = []

    def handler(event: Event):
        received.append(event)

    bus.subscribe("crawl.started", handler)

    event = Event(
        timestamp=datetime.now(timezone.utc),
        event_type="crawl.started",
        data={"url": "https://nba.com"},
    )
    bus.publish(event)

    assert len(received) == 1
    assert received[0] == event


def test_event_bus_only_notifies_matching_subscribers():
    """Only subscribers to a specific event type are notified"""
    from datetime import datetime, timezone

    bus = EventBus()
    crawl_events: list[Event] = []
    dom_events: list[Event] = []

    bus.subscribe("crawl.started", lambda e: crawl_events.append(e))
    bus.subscribe("dom.loaded", lambda e: dom_events.append(e))

    crawl_event = Event(
        timestamp=datetime.now(timezone.utc),
        event_type="crawl.started",
        data={"url": "https://nba.com"},
    )
    dom_event = Event(
        timestamp=datetime.now(timezone.utc),
        event_type="dom.loaded",
        data={"url": "https://nba.com"},
    )

    bus.publish(crawl_event)
    bus.publish(dom_event)

    assert len(crawl_events) == 1
    assert len(dom_events) == 1
    assert crawl_events[0].event_type == "crawl.started"
    assert dom_events[0].event_type == "dom.loaded"


def test_event_bus_multiple_subscribers_same_type():
    """Multiple subscribers can listen to the same event type"""
    from datetime import datetime, timezone

    bus = EventBus()
    subscriber1: list[Event] = []
    subscriber2: list[Event] = []

    bus.subscribe("crawl.started", lambda e: subscriber1.append(e))
    bus.subscribe("crawl.started", lambda e: subscriber2.append(e))

    event = Event(
        timestamp=datetime.now(timezone.utc),
        event_type="crawl.started",
        data={"url": "https://nba.com"},
    )
    bus.publish(event)

    assert len(subscriber1) == 1
    assert len(subscriber2) == 1
    assert subscriber1[0] == event
    assert subscriber2[0] == event


def test_event_bus_publish_without_subscribers():
    """Publishing without subscribers should not error"""
    from datetime import datetime, timezone

    bus = EventBus()

    event = Event(
        timestamp=datetime.now(timezone.utc),
        event_type="crawl.started",
        data={"url": "https://nba.com"},
    )

    # Should not raise any errors
    bus.publish(event)

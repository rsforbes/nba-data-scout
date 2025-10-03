"""Basic crawl example showing PlaywrightEngine and EventLog in action.

This example demonstrates:
- Setting up FileEventLog for durable storage
- Using PlaywrightEngine to fetch a page
- Subscribing to events in real-time
- Replaying events after crawl completes
"""

import asyncio
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog


async def main():
    """Run a basic crawl and show event flow."""
    # Create event log (will store to examples/events.jsonl)
    log_file = Path(__file__).parent / "events.jsonl"
    event_log = FileEventLog(str(log_file))

    print(f"Event log: {log_file}")
    print("=" * 60)

    # Subscribe to events for real-time monitoring
    def on_crawl_started(event):
        print(f"[START] Crawling: {event.data['url']}")

    def on_dom_loaded(event):
        html_length = event.data.get("html_length", 0)
        print(f"[DOM] Loaded: {html_length:,} characters")

    def on_network_request(event):
        print(f"[NET] Request: {event.data['url']}")

    def on_crawl_completed(event):
        print(f"[DONE] Completed: {event.data['url']}")

    def on_crawl_failed(event):
        print(f"[FAIL] Failed: {event.data['url']} - {event.data['error']}")

    # Subscribe to events
    event_log.subscribe("crawl.started", on_crawl_started)
    event_log.subscribe("dom.loaded", on_dom_loaded)
    event_log.subscribe("network.requested", on_network_request)
    event_log.subscribe("crawl.completed", on_crawl_completed)
    event_log.subscribe("crawl.failed", on_crawl_failed)

    # Create engine and crawl
    engine = PlaywrightEngine(event_log)
    await engine.start()

    try:
        # Crawl NBA.com
        await engine.discover("https://www.nba.com")
    finally:
        await engine.stop()
        event_log.close()

    print("\n" + "=" * 60)
    print("Event Replay Summary:")
    print("=" * 60)

    # Replay events to show what was captured
    replay_log = FileEventLog(str(log_file))
    all_events = list(replay_log.replay())
    replay_log.close()

    print(f"\nTotal events captured: {len(all_events)}")

    # Show breakdown by type
    event_counts = {}
    for event in all_events:
        event_counts[event.event_type] = event_counts.get(event.event_type, 0) + 1

    print("\nEvent breakdown:")
    for event_type, count in sorted(event_counts.items()):
        print(f"  {event_type}: {count}")

    # Show all network requests
    replay_log2 = FileEventLog(str(log_file))
    network_events = list(replay_log2.replay(["network.requested"]))
    replay_log2.close()

    if network_events:
        print(f"\nNetwork requests ({len(network_events)}):")
        for event in network_events[:10]:  # Show first 10
            print(f"  - {event.data['url']}")
        if len(network_events) > 10:
            print(f"  ... and {len(network_events) - 10} more")


if __name__ == "__main__":
    asyncio.run(main())

"""Example: Basic crawl showing event subscription and replay.

This example demonstrates:
- Creating a FileEventLog for durable event storage
- Subscribing to events for real-time monitoring
- Using PlaywrightEngine to fetch pages
- Replaying events after crawl completes

Key Concepts:
- Event subscription with lambdas
- Event types: crawl.started, dom.loaded, crawl.completed
- Event log replay and analysis

Output:
- Event log written to: examples/output/basic_crawl_events.jsonl
- Console output shows events as they occur, then summary after replay
"""

import asyncio
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog


async def main():
    """Crawl NBA.com with real-time event monitoring."""
    log_file = Path(__file__).parent / "output" / "basic_crawl_events.jsonl"
    print(f"Event log: {log_file}\n")

    # Create durable event log (stores events to file)
    event_log = FileEventLog(str(log_file))

    # Subscribe to events - these lambdas print events as they happen
    event_log.subscribe(
        "crawl.started", lambda e: print(f"[START] {e.data['url']}")
    )
    event_log.subscribe(
        "dom.loaded",
        lambda e: print(f"[DOM] {e.data.get('html_length', 0):,} characters"),
    )
    event_log.subscribe(
        "crawl.completed", lambda e: print(f"[DONE] {e.data['url']}")
    )

    # Create browser engine and start crawling
    engine = PlaywrightEngine(event_log)
    await engine.start()
    try:
        await engine.discover("https://www.nba.com")
    finally:
        await engine.stop()

    # Replay all events from the log and show summary
    all_events = list(event_log.replay())
    event_log.close()

    print(f"\nTotal events captured: {len(all_events)}")

    # Count events by type
    counts = {}
    for event in all_events:
        counts[event.event_type] = counts.get(event.event_type, 0) + 1

    for event_type, count in sorted(counts.items()):
        print(f"  {event_type}: {count}")


if __name__ == "__main__":
    asyncio.run(main())

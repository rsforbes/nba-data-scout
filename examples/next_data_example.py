"""Example: Extract __NEXT_DATA__ from NBA.com game page.

This example demonstrates:
- NextDataInspector extracting __NEXT_DATA__ script tags
- Parsing embedded JSON from server-rendered Next.js pages
- Displaying structured data from discovered content
- Event-driven data extraction

Key Concepts:
- JSON extraction from script tags
- Next.js data structure inspection
- Event subscription for extraction monitoring
- Data analysis from embedded page props

Output:
- Event log written to: examples/output/next_data_example.jsonl
- Console shows extraction confirmation and data preview
"""

import asyncio
import json
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.inspection.next_data_inspector import NextDataInspector


async def main():
    """Extract and display __NEXT_DATA__ from an NBA game page."""
    log_file = Path(__file__).parent / "output" / "next_data_example.jsonl"
    print(f"Event log: {log_file}\n")

    # Create durable event log (stores events to file)
    event_log = FileEventLog(str(log_file))

    # Subscribe to events - this lambda will be called when data is discovered
    event_log.subscribe(
        "next_data.discovered",
        lambda e: print(f"Extracted __NEXT_DATA__ from {e.data['url']}\n"),
    )

    # Create inspector - it automatically subscribes to "dom.loaded" events
    _ = NextDataInspector(event_log)

    # Create browser engine
    engine = PlaywrightEngine(event_log)

    # Start browser and crawl
    await engine.start()
    try:
        await engine.discover("https://www.nba.com/game/mel-vs-nop-0012500009")
    finally:
        await engine.stop()

    # Replay events from the log to analyze results
    events = list(event_log.replay(["next_data.discovered"]))
    event_log.close()

    if events:
        data = events[0].data["data"]
        print(f"Top-level keys: {list(data.keys())}\n")
        print("Data preview (first 500 chars):")
        print(json.dumps(data, indent=2)[:500])
        print("...")
    else:
        print("No __NEXT_DATA__ found")


if __name__ == "__main__":
    asyncio.run(main())

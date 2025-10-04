"""Example: Event-driven link discovery with HTMLLinkInspector.

This example demonstrates:
- Event-driven inspector pattern
- HTMLLinkInspector discovering links from <a>, <script>, <link> tags
- How inspectors subscribe to events (dom.loaded) and publish discoveries
  (link.discovered)
- Grouping results by source type

Key Concepts:
- Inspector auto-subscription to events
- Link discovery from multiple HTML element types
- Event replay with filtering by type
- Real-time event monitoring during crawl

Output:
- Event log written to: examples/output/html_link_events.jsonl
- Console shows links as discovered, then summary by source type
"""

import asyncio
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.inspection.html_link_inspector import HTMLLinkInspector


async def main():
    """Crawl NBA.com and discover links in real-time."""
    log_file = Path(__file__).parent / "output" / "html_link_events.jsonl"
    print(f"Event log: {log_file}\n")

    # Create durable event log (stores events to file)
    event_log = FileEventLog(str(log_file))

    # Subscribe to see links as they're discovered in real-time
    event_log.subscribe(
        "link.discovered",
        lambda e: print(f"[{e.data['source']}] {e.data['url']}"),
    )

    # Wire up components - inspector automatically subscribes to "dom.loaded"
    _ = HTMLLinkInspector(event_log)

    # Create browser engine
    engine = PlaywrightEngine(event_log)

    # Start browser and crawl
    await engine.start()
    try:
        await engine.discover("https://www.nba.com")
    finally:
        await engine.stop()

    # Replay events from log and summarize by source type
    link_events = list(event_log.replay(["link.discovered"]))
    event_log.close()

    print(f"\nTotal links discovered: {len(link_events)}")

    # Group links by source type (html_a_tag, html_script, html_link)
    by_source = {}
    for event in link_events:
        source = event.data["source"]
        by_source.setdefault(source, []).append(event.data["url"])

    for source, urls in sorted(by_source.items()):
        print(f"  {source}: {len(urls)} links")


if __name__ == "__main__":
    asyncio.run(main())

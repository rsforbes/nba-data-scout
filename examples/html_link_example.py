"""HTMLLinkInspector example showing automatic link discovery.

This example demonstrates:
- Using HTMLLinkInspector to discover links from HTML
- How inspectors subscribe to events and publish discoveries
- Event-driven architecture in action
- Analyzing discovered links by source type
"""

import asyncio
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.inspection.html_link_inspector import HTMLLinkInspector


async def main():
    """Run a crawl with HTMLLinkInspector to discover links."""
    # Create event log
    log_file = Path(__file__).parent / "output" / "link_inspector_events.jsonl"
    event_log = FileEventLog(str(log_file))

    print(f"Event log: {log_file}")
    print("=" * 60)

    # Subscribe to events for real-time monitoring
    def on_crawl_started(event):
        print(f"[START] Crawling: {event.data['url']}")

    def on_link_discovered(event):
        url = event.data["url"]
        source = event.data["source"]
        print(f"[LINK] {source}: {url}")

    def on_crawl_completed(event):
        print(f"[DONE] Completed: {event.data['url']}")

    # Subscribe to events
    event_log.subscribe("crawl.started", on_crawl_started)
    event_log.subscribe("link.discovered", on_link_discovered)
    event_log.subscribe("crawl.completed", on_crawl_completed)

    # Wire up components (event-driven architecture)
    engine = PlaywrightEngine(event_log)
    _ = HTMLLinkInspector(event_log)  # Auto-subscribes to dom.loaded

    print("\nComponents wired up:")
    print("  - PlaywrightEngine publishes: crawl.*, dom.loaded, network.*")
    print("  - HTMLLinkInspector subscribes: dom.loaded")
    print("  - HTMLLinkInspector publishes: link.discovered")
    print()

    await engine.start()

    try:
        # Crawl NBA.com - inspector will automatically discover links
        await engine.discover("https://www.nba.com")
    finally:
        await engine.stop()
        event_log.close()

    print("\n" + "=" * 60)
    print("Link Discovery Summary:")
    print("=" * 60)

    # Replay and analyze discovered links
    replay_log = FileEventLog(str(log_file))
    link_events = list(replay_log.replay(["link.discovered"]))
    replay_log.close()

    print(f"\nTotal links discovered: {len(link_events)}")

    # Group by source type
    links_by_source = {}
    for event in link_events:
        source = event.data["source"]
        links_by_source.setdefault(source, []).append(event.data["url"])

    print("\nBreakdown by source:")
    for source, urls in sorted(links_by_source.items()):
        print(f"  {source}: {len(urls)} links")

    # Show sample links from each source
    print("\nSample links by source:")
    for source, urls in sorted(links_by_source.items()):
        print(f"\n  {source}:")
        for url in urls[:5]:
            print(f"    - {url}")
        if len(urls) > 5:
            print(f"    ... and {len(urls) - 5} more")


if __name__ == "__main__":
    asyncio.run(main())

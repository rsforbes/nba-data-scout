"""Example: Link discovery from JavaScript with JavascriptLinkInspector.

This example demonstrates:
- JavascriptLinkInspector extracting ALL links from JavaScript code
- Discovering fetch() calls, absolute URLs, and relative paths
- Event-driven link discovery (consistent with HTMLLinkInspector)
- Grouping results by source type (js_fetch, js_absolute, js_path)

Key Concepts:
- JavaScript parsing for URLs/links (extracts ALL, doesn't filter)
- Deduplication of discovered links
- Source tracking (how each link was discovered)
- Automatic resolution of relative to absolute URLs
- URLClassifier handles filtering (APIs, CDN, etc.) - not the inspector

Output:
- Event log written to: examples/output/javascript_link_events.jsonl
- Console shows links as discovered, then summary by source
"""

import asyncio
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.inspection.javascript_link_inspector import JavascriptLinkInspector
from nba_data_scout.storage.blob_store import BlobStore


async def main():
    """Crawl NBA.com and discover links from JavaScript in real-time."""
    output_dir = Path(__file__).parent / "output"
    log_file = output_dir / "javascript_link_events.jsonl"
    blob_dir = output_dir / "blobs"

    print(f"Event log: {log_file}")
    print(f"Blob storage: {blob_dir}\n")

    # Create event log and blob store
    event_log = FileEventLog(str(log_file))
    blob_store = BlobStore(str(blob_dir))

    # Subscribe to see links as they're discovered in real-time
    event_log.subscribe(
        "link.discovered",
        lambda e: print(f"[{e.data['source']:15}] {e.data['url']}"),
    )

    # Wire up components - inspector automatically subscribes to "dom.loaded"
    _ = JavascriptLinkInspector(event_log, blob_store)

    # Create browser engine with blob storage
    engine = PlaywrightEngine(event_log, blob_store)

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

    # Group links by source type
    by_source = {}
    for event in link_events:
        source = event.data["source"]
        by_source.setdefault(source, []).append(event.data["url"])

    print("\nBy source type:")
    for source, urls in sorted(by_source.items()):
        print(f"  {source}: {len(urls)} links")

    # Show sample of each type
    print("\nSample links:")
    for source, urls in sorted(by_source.items()):
        print(f"\n  {source}:")
        for url in urls[:3]:  # Show first 3 of each type
            print(f"    - {url}")
        if len(urls) > 3:
            print(f"    ... and {len(urls) - 3} more")


if __name__ == "__main__":
    asyncio.run(main())

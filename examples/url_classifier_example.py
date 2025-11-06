"""Example: URL classification with URLClassifier.

This example demonstrates:
- URLClassifier categorizing discovered links
- Configuration-based classification (API, CDN, etc.)
- Ignoring social media and external URLs
- Real-time event publishing (link.discovered -> api.discovered/cdn.discovered)
- Tunable classification without code changes

Key Concepts:
- Layer 4 filtering: Classifies links discovered in Layer 3
- External YAML configuration for URL patterns
- Multi-category classification (API endpoints, CDN content)
- Ignore rules for social media and external services
- Event-driven architecture (subscribes to link.discovered)

Output:
- Event log written to: examples/output/url_classifier_events.jsonl
- Console shows links as they're classified
- Summary shows counts by category

Configuration:
- Edit config/url_classification.yaml to customize classification rules
- Add/remove domains, paths, extensions without code changes
"""

import asyncio
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.filtering.url_classifier import URLClassifier
from nba_data_scout.inspection.html_link_inspector import HTMLLinkInspector
from nba_data_scout.inspection.javascript_link_inspector import JavascriptLinkInspector
from nba_data_scout.storage.blob_store import BlobStore


async def main():
    """Crawl NBA.com and classify discovered links in real-time."""
    output_dir = Path(__file__).parent / "output"
    log_file = output_dir / "url_classifier_events.jsonl"
    blob_dir = output_dir / "blobs"

    print(f"Event log: {log_file}")
    print(f"Blob storage: {blob_dir}")
    print("Config: config/url_classification.yaml\n")

    # Create event log and blob store
    event_log = FileEventLog(str(log_file))
    blob_store = BlobStore(str(blob_dir))

    # Subscribe to see classifications in real-time
    event_log.subscribe(
        "api.discovered",
        lambda e: print(f"[API] {e.data['url']}"),
    )
    event_log.subscribe(
        "cdn.discovered",
        lambda e: print(f"[CDN] {e.data['url']}"),
    )

    # Wire up components - all subscribe to events automatically
    _ = HTMLLinkInspector(event_log, blob_store)
    _ = JavascriptLinkInspector(event_log, blob_store)
    _ = URLClassifier(event_log)  # Loads config/url_classification.yaml

    # Create browser engine with blob storage
    engine = PlaywrightEngine(event_log, blob_store)

    # Start browser and crawl
    await engine.start()
    try:
        await engine.discover("https://www.nba.com")
    finally:
        await engine.stop()

    # Replay events from log and summarize
    api_events = list(event_log.replay(["api.discovered"]))
    cdn_events = list(event_log.replay(["cdn.discovered"]))
    link_events = list(event_log.replay(["link.discovered"]))
    event_log.close()

    print("\n=== Classification Summary ===")
    print(f"Total links discovered: {len(link_events)}")
    print(f"Classified as API: {len(api_events)}")
    print(f"Classified as CDN: {len(cdn_events)}")
    ignored_count = len(link_events) - len(api_events) - len(cdn_events)
    print(f"Ignored (social media, etc.): {ignored_count}")

    # Show sample API endpoints
    print("\n=== Sample API Endpoints ===")
    for event in api_events[:5]:
        print(f"  {event.data['url']}")
    if len(api_events) > 5:
        print(f"  ... and {len(api_events) - 5} more")

    # Show sample CDN URLs
    if cdn_events:
        print("\n=== Sample CDN URLs ===")
        for event in cdn_events[:3]:
            print(f"  {event.data['url']}")
        if len(cdn_events) > 3:
            print(f"  ... and {len(cdn_events) - 3} more")

    # Group API URLs by source
    print("\n=== API Sources ===")
    by_source = {}
    for event in api_events:
        source = event.data["source"]
        by_source.setdefault(source, []).append(event.data["url"])

    for source, urls in sorted(by_source.items()):
        print(f"  {source}: {len(urls)} APIs")


if __name__ == "__main__":
    asyncio.run(main())

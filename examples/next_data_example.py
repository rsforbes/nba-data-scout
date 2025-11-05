"""Example: Extract __NEXT_DATA__ from NBA.com game page.

This example demonstrates:
- NextDataInspector extracting __NEXT_DATA__ script tags
- Parsing embedded JSON from server-rendered Next.js pages
- BlobStore integration for retrieving large HTML content
- Displaying structured data from discovered content
- Event-driven data extraction

Key Concepts:
- JSON extraction from script tags
- Next.js data structure inspection
- Event subscription for extraction monitoring
- Data analysis from embedded page props
- Automatic handling of blob references vs inline HTML

Output:
- Event log written to: examples/output/next_data_example.jsonl
- Large HTML stored in: examples/output/blobs/
- Console shows extraction confirmation and data preview
"""

import asyncio
import json
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.inspection.next_data_inspector import NextDataInspector
from nba_data_scout.storage.blob_store import BlobStore


async def main():
    """Extract and display __NEXT_DATA__ from an NBA game page."""
    output_dir = Path(__file__).parent / "output"
    log_file = output_dir / "next_data_example.jsonl"
    blob_dir = output_dir / "blobs"

    print(f"Event log: {log_file}")
    print(f"Blob storage: {blob_dir}\n")

    # Create durable event log and blob store
    event_log = FileEventLog(str(log_file))
    blob_store = BlobStore(str(blob_dir))

    # Subscribe to events - this lambda will be called when data is discovered
    event_log.subscribe(
        "next_data.discovered",
        lambda e: print(f"Extracted __NEXT_DATA__ from {e.data['url']}\n"),
    )

    # Create inspector - needs blob_store to retrieve HTML
    _ = NextDataInspector(event_log, blob_store)

    # Create browser engine with blob storage
    engine = PlaywrightEngine(event_log, blob_store)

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
        event_data = events[0].data

        # Get data - either inline or from blob_store
        if "data" in event_data:
            data = event_data["data"]
            print("Data stored INLINE")
        elif "data_ref" in event_data:
            print("Data stored in BLOB:")
            ref = event_data["data_ref"]
            print(f"  Hash: {ref['hash'][:20]}...")
            print(f"  Path: {ref['path']}")
            print(f"  Size: {ref['size']:,} bytes\n")

            # Retrieve from blob_store
            json_content = blob_store.retrieve(ref["hash"])
            data = json.loads(json_content)
            print(f"Retrieved {len(json_content):,} bytes from blob")
        else:
            print("No data found in event")
            data = None

        if data:
            print(f"\nTop-level keys: {list(data.keys())}")
            print("\nData preview (first 500 chars):")
            print(json.dumps(data, indent=2)[:500])
            print("...")
    else:
        print("No __NEXT_DATA__ found")


if __name__ == "__main__":
    asyncio.run(main())

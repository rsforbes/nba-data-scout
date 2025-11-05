"""Example: Blob storage for large content with event replay.

This example demonstrates:
- BlobStore for content-addressable storage (SHA256 hashing)
- Automatic storage of large HTML (>4KB) outside event log
- Content deduplication (same content = same hash, stored once)
- How to retrieve content from blob references in events

Key Concepts:
- Content-addressable storage with SHA256
- JSONL stays small (references only), blobs stored separately
- Event data contains html_ref (pointer) instead of html (content)
- BlobStore.retrieve() to get content back
- Automatic 2-char prefix sharding for filesystem efficiency

Output:
- Event log: examples/output/blob_storage_events.jsonl (small!)
- Blobs: examples/output/blobs/XX/sha256hash.html (large content)
- Console shows size comparison: with vs without blob storage
"""

import asyncio
import json
from pathlib import Path

from nba_data_scout.discovery.playwright_engine import PlaywrightEngine
from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.storage.blob_store import BlobStore


async def main():
    """Crawl with blob storage and compare event log sizes."""
    output_dir = Path(__file__).parent / "output"
    log_file = output_dir / "blob_storage_events.jsonl"
    blob_dir = output_dir / "blobs"

    print(f"Event log: {log_file}")
    print(f"Blob storage: {blob_dir}\n")

    # Create event log and blob store
    event_log = FileEventLog(str(log_file))
    blob_store = BlobStore(str(blob_dir))

    # Subscribe to see what's happening
    event_log.subscribe(
        "dom.loaded",
        lambda e: print(
            f"[DOM] {e.data['html_length']:,} bytes "
            + f"-> {'blob_ref' if 'html_ref' in e.data else 'inline'}"
        ),
    )

    # Create engine WITH blob_store
    engine = PlaywrightEngine(event_log, blob_store)

    # Crawl a page
    await engine.start()
    try:
        await engine.discover("https://www.nba.com")
    finally:
        await engine.stop()

    # Replay and analyze results
    dom_events = list(event_log.replay(["dom.loaded"]))
    event_log.close()

    if dom_events:
        event = dom_events[0]
        data = event.data

        print(f"\nHTML size: {data['html_length']:,} bytes")
        print(f"Threshold: {PlaywrightEngine.BLOB_THRESHOLD:,} bytes")

        if "html_ref" in data:
            print("\nContent stored as BLOB:")
            ref = data["html_ref"]
            print(f"  Hash: {ref['hash'][:20]}...")
            print(f"  Path: {ref['path']}")
            print(f"  Type: {ref['content_type']}")
            print(f"  Size: {ref['size']:,} bytes")

            # Retrieve content from blob_store
            html = blob_store.retrieve(ref["hash"])
            print(f"\nRetrieved {len(html):,} characters from blob")
            print(f"Preview: {html[:100]}...")

            # Show event log size vs blob size
            event_json = json.dumps(
                {
                    "timestamp": event.timestamp.isoformat(),
                    "event_type": event.event_type,
                    "data": data,
                }
            )
            print(f"\nEvent log entry: {len(event_json):,} bytes (just reference)")
            print(f"Blob file: {ref['size']:,} bytes (actual content)")
            print(
                f"Space saved: {ref['size'] - len(event_json):,} bytes "
                + f"({100 * (ref['size'] - len(event_json)) / ref['size']:.1f}%)"
            )

            # Show blob file structure
            blob_path = blob_dir / ref["path"]
            print(f"\nBlob file exists: {blob_path.exists()}")
            print(f"Full path: {blob_path}")
        else:
            print("\nContent stored INLINE (small page)")
            print(f"HTML preview: {data['html'][:100]}...")

        # Show directory structure
        print("\nBlob directory structure:")
        if blob_dir.exists():
            for shard_dir in sorted(blob_dir.iterdir()):
                if shard_dir.is_dir():
                    blob_files = list(shard_dir.iterdir())
                    print(f"  {shard_dir.name}/ ({len(blob_files)} files)")


if __name__ == "__main__":
    asyncio.run(main())

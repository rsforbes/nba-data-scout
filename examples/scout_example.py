"""Example: Simple crawling with Scout orchestrator.

This example demonstrates the Scout API - a simple interface that wires
all components together automatically.

Key Concepts:
- Scout automatically creates EventLog, BlobStore, Engine, Inspectors, Classifier
- Simple configuration via ScoutConfig
- All components work together seamlessly
- Clean API hides complexity

Compare this to other examples that manually wire components (advanced usage).

Output:
- Event log: examples/output/scout_events.jsonl
- Blob storage: examples/output/blobs/
- Console shows discovered APIs and links
"""

import asyncio

from nba_data_scout.config import ScoutConfig
from nba_data_scout.scout import Scout


async def main():
    """Crawl NBA.com using Scout - simple orchestrator API."""

    # Load default config and customize for this example
    base_config = ScoutConfig.from_file()

    # Create Scout with customized configuration
    scout = Scout(
        seed_urls=["https://www.nba.com"],
        config=ScoutConfig(
            max_depth=0,  # Only crawl seed URL (don't follow links)
            follow_links=False,
            rate_limit_delay=base_config.rate_limit_delay,
            max_concurrent_requests=base_config.max_concurrent_requests,
            output_dir="examples/output",
            event_log_path="scout_events.jsonl",
            blob_store_path="blobs",  # Shared across all examples
            engine=base_config.engine,
            inspectors=base_config.inspectors,
            enable_processor=base_config.enable_processor,
            processor_config=base_config.processor_config,
            enable_classifier=base_config.enable_classifier,
            registry=base_config.registry,
        ),
    )

    print("Scout configuration:")
    print(f"  Seed URLs: {scout.seed_urls}")
    print(f"  Max depth: {scout.config.max_depth}")
    print(f"  Output: {scout.config.output_dir}\n")

    # Subscribe to see what's discovered in real-time
    scout.event_log.subscribe(
        "api.discovered", lambda e: print(f"[API] {e.data['url']}")
    )

    scout.event_log.subscribe(
        "url.discovered",
        lambda e: print(f"[LINK] {e.data['source']:15} {e.data['url']}"),
    )

    # Run discovery
    print("Starting discovery...\n")
    await scout.discover()

    # Summarize results
    api_events = list(scout.event_log.replay(["api.discovered"]))
    link_events = list(scout.event_log.replay(["url.discovered"]))
    dom_events = list(scout.event_log.replay(["dom.loaded"]))

    print("\n=== Discovery Summary ===")
    print(f"Pages crawled: {len(dom_events)}")
    print(f"Total links discovered: {len(link_events)}")
    print(f"APIs discovered: {len(api_events)}")

    # Group APIs by domain
    if api_events:
        print("\n=== APIs by Domain ===")
        by_domain = {}
        for event in api_events:
            from urllib.parse import urlparse

            domain = urlparse(event.data["url"]).netloc
            by_domain.setdefault(domain, []).append(event.data["url"])

        for domain, urls in sorted(by_domain.items()):
            print(f"  {domain}: {len(urls)} APIs")
            for url in urls[:3]:  # Show first 3
                print(f"    - {url}")
            if len(urls) > 3:
                print(f"    ... and {len(urls) - 3} more")

    # Cleanup
    scout.close()


if __name__ == "__main__":
    asyncio.run(main())

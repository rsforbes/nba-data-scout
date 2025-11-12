"""Example: Customizing Scout with configuration.

This example demonstrates Scout's configuration-driven architecture.
Components (engines, inspectors, classifier) can be enabled/disabled
without modifying Scout's code.

Key Concepts:
- Configuration-driven component loading
- Enable/disable inspectors selectively
- Enable/disable URL classifier
- Extensible: new components can be added to registries

Use Cases:
- Only HTML inspection (skip JavaScript parsing)
- Disable classification (keep all discovered links)
- Custom component combinations

Output:
- Event log: scout_output/events.jsonl
- Console shows configuration impact
"""

import asyncio

from nba_data_scout.config import ScoutConfig
from nba_data_scout.scout import Scout


async def example_minimal_config():
    """Minimal config - only HTML inspector, no classifier."""
    print("=== Example 1: Minimal Configuration ===")
    print("Only HTML inspector, no URL classification\n")

    base_config = ScoutConfig.from_file()
    scout = Scout(
        seed_urls=["https://example.com"],
        config=ScoutConfig(
            max_depth=0,
            follow_links=False,
            rate_limit_delay=base_config.rate_limit_delay,
            max_concurrent_requests=base_config.max_concurrent_requests,
            output_dir="examples/output",
            event_log_path="scout_custom_minimal.jsonl",
            blob_store_path="blobs",
            engine=base_config.engine,
            inspectors=["html_link"],  # Only HTML, skip JS/NextData
            enable_processor=base_config.enable_processor,
            processor_config=base_config.processor_config,
            enable_classifier=False,  # Skip URL classification
            registry=base_config.registry,
        ),
    )

    print(f"Enabled inspectors: {scout.config.inspectors}")
    print(f"Classifier enabled: {scout.config.enable_classifier}")
    print(f"Number of inspectors created: {len(scout.inspectors)}\n")

    await scout.discover()

    # Check what was discovered
    link_events = list(scout.event_log.replay(["url.discovered"]))
    api_events = list(scout.event_log.replay(["api.discovered"]))

    print(f"Links discovered: {len(link_events)}")
    print(f"APIs classified: {len(api_events)} (should be 0 - classifier disabled)")

    scout.close()


async def example_selective_inspectors():
    """Selective inspectors - HTML + JavaScript only."""
    print("\n=== Example 2: Selective Inspectors ===")
    print("HTML + JavaScript inspectors, skip NextData\n")

    base_config = ScoutConfig.from_file()
    scout = Scout(
        seed_urls=["https://example.com"],
        config=ScoutConfig(
            max_depth=0,
            follow_links=False,
            rate_limit_delay=base_config.rate_limit_delay,
            max_concurrent_requests=base_config.max_concurrent_requests,
            output_dir="examples/output",
            event_log_path="scout_custom_selective.jsonl",
            blob_store_path="blobs",
            engine=base_config.engine,
            inspectors=["html_link", "javascript_link"],  # Skip nextdata
            enable_processor=base_config.enable_processor,
            processor_config=base_config.processor_config,
            enable_classifier=True,
            registry=base_config.registry,
        ),
    )

    print(f"Enabled inspectors: {scout.config.inspectors}")
    print(f"Number of inspectors created: {len(scout.inspectors)}\n")

    await scout.discover()

    # Check sources
    link_events = list(scout.event_log.replay(["url.discovered"]))
    sources = set(e.data["source"] for e in link_events)

    print(f"Links discovered: {len(link_events)}")
    print(f"Sources found: {sources}")
    print("(Should NOT contain 'nextdata' sources)")

    scout.close()


async def example_full_config():
    """Full config - all inspectors + classifier."""
    print("\n=== Example 3: Full Configuration ===")
    print("All inspectors + URL classifier enabled (default)\n")

    base_config = ScoutConfig.from_file()
    scout = Scout(
        seed_urls=["https://example.com"],
        config=ScoutConfig(
            max_depth=0,
            follow_links=False,
            rate_limit_delay=base_config.rate_limit_delay,
            max_concurrent_requests=base_config.max_concurrent_requests,
            output_dir="examples/output",
            event_log_path="scout_custom_full.jsonl",
            blob_store_path="blobs",
            engine=base_config.engine,
            inspectors=base_config.inspectors,
            enable_processor=base_config.enable_processor,
            processor_config=base_config.processor_config,
            enable_classifier=base_config.enable_classifier,
            registry=base_config.registry,
        ),
    )

    print(f"Enabled inspectors: {scout.config.inspectors}")
    print(f"Classifier enabled: {scout.config.enable_classifier}")
    print(f"Number of inspectors created: {len(scout.inspectors)}\n")

    await scout.discover()

    link_events = list(scout.event_log.replay(["url.discovered"]))
    api_events = list(scout.event_log.replay(["api.discovered"]))

    print(f"Links discovered: {len(link_events)}")
    print(f"APIs classified: {len(api_events)}")

    scout.close()


async def main():
    """Run all configuration examples."""
    await example_minimal_config()
    await example_selective_inspectors()
    await example_full_config()

    print("\n=== Summary ===")
    print("Scout's configuration-driven architecture allows:")
    print("  - Enabling/disabling inspectors without code changes")
    print("  - Enabling/disabling URL classification")
    print("  - Future: switching discovery engines (playwright, beautifulsoup)")
    print("\nNew components can be added to ENGINES and INSPECTORS registries")
    print("in scout.py without modifying Scout's core logic.")


if __name__ == "__main__":
    asyncio.run(main())

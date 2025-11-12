"""Example: File-based configuration with Scout.

This example demonstrates Scout's flexible configuration system:
- YAML files for version-controlled defaults
- .env files for environment-specific overrides
- Environment variables for runtime overrides

Key Concepts:
- Hybrid configuration (YAML + .env + environment variables)
- Configuration precedence: env vars > .env > YAML > defaults
- Separation of config from code (12-factor app methodology)

Use Cases:
- Development vs production environments
- Team-shared defaults with personal overrides
- CI/CD pipelines with environment-specific settings

Configuration Priority:
1. Environment variables (SCOUT_*) - highest
2. .env file
3. config YAML file
4. ScoutConfig defaults - lowest

Output:
- Event log: configured output_dir/events.jsonl
- Console shows configuration sources
"""

import asyncio
import os
from pathlib import Path

from nba_data_scout.config import ScoutConfig
from nba_data_scout.scout import Scout


async def example_default_config():
    """Load from default config/scout_config.yaml."""
    print("=== Example 1: Default Configuration ===")
    print("Loads from config/scout_config.yaml + .env (if exists)")
    print("(output_dir overridden for examples)")
    print()

    # Uses defaults from config/scout_config.yaml
    # Override paths to keep example output in examples/output
    base_config = ScoutConfig.from_file()

    scout = Scout(
        seed_urls=["https://example.com"],
        config=ScoutConfig(
            max_depth=base_config.max_depth,
            follow_links=base_config.follow_links,
            rate_limit_delay=base_config.rate_limit_delay,
            max_concurrent_requests=base_config.max_concurrent_requests,
            output_dir="examples/output",
            event_log_path="scout_config_defaults.jsonl",
            blob_store_path="blobs",  # Shared
            engine=base_config.engine,
            inspectors=base_config.inspectors,
            enable_processor=base_config.enable_processor,
            processor_config=base_config.processor_config,
            enable_classifier=base_config.enable_classifier,
            registry=base_config.registry,
        ),
    )

    print(f"Max depth: {scout.config.max_depth}")
    print(f"Output dir: {scout.config.output_dir}")
    print(f"Inspectors: {scout.config.inspectors}")
    print()

    await scout.discover()
    scout.close()


async def example_custom_yaml():
    """Load from custom YAML config file."""
    print("=== Example 2: Custom YAML Config ===")
    print("Loads from custom YAML file")
    print()

    # Create custom config file
    config_dir = Path("examples/output/config")
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / "custom.yaml"

    config_file.write_text(
        """
discovery:
  engine: "playwright"
  inspectors:
    - "html_link"
  max_depth: 2
  follow_links: true

filtering:
  enable_classifier: false

storage:
  output_dir: "examples/output"
  event_log_path: "scout_config_custom_yaml.jsonl"
  blob_store_path: "blobs"
"""
    )

    # Load from custom config file
    scout = Scout(seed_urls=["https://example.com"], config_path=str(config_file))

    print(f"Max depth: {scout.config.max_depth}")
    print(f"Follow links: {scout.config.follow_links}")
    print(f"Inspectors: {scout.config.inspectors}")
    print(f"Classifier: {scout.config.enable_classifier}")
    print()

    await scout.discover()
    scout.close()


async def example_env_overrides():
    """Use .env file to override YAML config."""
    print("=== Example 3: .env Overrides ===")
    print(".env file overrides YAML settings")
    print()

    # Create YAML config
    config_dir = Path("examples/output/config")
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / "base.yaml"

    config_file.write_text(
        """
discovery:
  max_depth: 0
  follow_links: false

storage:
  output_dir: "examples/output"
  event_log_path: "scout_config_yaml.jsonl"
  blob_store_path: "blobs"
"""
    )

    # Create .env file (overrides YAML)
    env_file = config_dir / "custom.env"
    env_file.write_text(
        """
SCOUT_MAX_DEPTH=3
SCOUT_FOLLOW_LINKS=true
SCOUT_EVENT_LOG_PATH=scout_config_env.jsonl
"""
    )

    # Load from both files
    scout = Scout(
        seed_urls=["https://example.com"],
        config_path=str(config_file),
        env_path=str(env_file),
    )

    print(f"Max depth: {scout.config.max_depth} (from .env, not YAML)")
    print(f"Follow links: {scout.config.follow_links} (from .env)")
    print(f"Output dir: {scout.config.output_dir} (from .env)")
    print()

    await scout.discover()
    scout.close()


async def example_env_vars_override_all():
    """Environment variables override everything."""
    print("=== Example 4: Environment Variables Override All ===")
    print("Runtime env vars override .env and YAML")
    print()

    # Create YAML config
    config_dir = Path("examples/output/config")
    config_dir.mkdir(parents=True, exist_ok=True)
    config_file = config_dir / "base2.yaml"

    config_file.write_text(
        """
discovery:
  max_depth: 0

storage:
  output_dir: "examples/output"
  event_log_path: "scout_config_yaml2.jsonl"
  blob_store_path: "blobs"
"""
    )

    # Create .env file
    env_file = config_dir / "custom2.env"
    env_file.write_text(
        """
SCOUT_MAX_DEPTH=3
SCOUT_EVENT_LOG_PATH=scout_config_env2.jsonl
"""
    )

    # Set environment variable (highest priority)
    os.environ["SCOUT_MAX_DEPTH"] = "5"
    os.environ["SCOUT_EVENT_LOG_PATH"] = "scout_config_envvar.jsonl"

    # Load from both files
    scout = Scout(
        seed_urls=["https://example.com"],
        config_path=str(config_file),
        env_path=str(env_file),
    )

    print(f"Max depth: {scout.config.max_depth} (from env var, not .env or YAML)")
    print(f"Event log path: {scout.config.event_log_path} (from env var)")
    print()

    # Clean up environment variables
    del os.environ["SCOUT_MAX_DEPTH"]
    del os.environ["SCOUT_EVENT_LOG_PATH"]

    await scout.discover()
    scout.close()


async def main():
    """Run all configuration examples."""
    await example_default_config()
    await example_custom_yaml()
    await example_env_overrides()
    await example_env_vars_override_all()

    print("=== Summary ===")
    print("Scout supports flexible configuration:")
    print("  1. Default: config/scout_config.yaml + .env")
    print("  2. Custom YAML: config_path parameter")
    print("  3. .env overrides: env_path parameter")
    print("  4. Runtime overrides: SCOUT_* environment variables")
    print()
    print("Priority: env vars > .env > YAML > defaults")
    print()
    print("This enables:")
    print("  - Team-shared defaults (YAML, version controlled)")
    print("  - Personal overrides (.env, gitignored)")
    print("  - CI/CD automation (environment variables)")


if __name__ == "__main__":
    asyncio.run(main())

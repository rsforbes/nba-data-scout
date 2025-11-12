"""Scout configuration."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from dotenv import load_dotenv


@dataclass
class ScoutConfig:  # pylint: disable=too-many-instance-attributes
    """Configuration for Scout crawler.

    All defaults come from scout_config.yaml (single source of truth).
    Create instances using ScoutConfig.from_file() or provide all parameters.

    Attributes:
        max_depth: Maximum crawl depth (0 = seed URLs only, 1 = seed + links, etc.)
        follow_links: Whether to follow discovered links
        rate_limit_delay: Delay in seconds between requests (0 = no delay)
        max_concurrent_requests: Maximum number of concurrent requests
        output_dir: Directory for event logs and blob storage
        event_log_path: Path to event log file (relative to output_dir)
        blob_store_path: Path to blob storage directory (relative to output_dir)
        engine: Discovery engine to use ("playwright", "beautifulsoup")
        inspectors: List of inspectors ("html_link", "javascript_link", "next_data")
        enable_processor: Whether to enable URL processing (dedupe + filter)
        processor_config: Path to URL filter configuration file
        enable_classifier: Whether to enable URL classification
        registry: Component registry mapping names to module.Class paths
    """

    max_depth: int
    follow_links: bool
    rate_limit_delay: float
    max_concurrent_requests: int
    output_dir: str
    event_log_path: str
    blob_store_path: str
    engine: str
    inspectors: List[str]
    enable_processor: bool
    processor_config: str
    enable_classifier: bool
    registry: Dict[str, Dict[str, str]]

    def __post_init__(self):  # pylint: disable=too-many-branches
        """Validate configuration."""
        if self.max_depth < 0:
            raise ValueError("max_depth must be >= 0")

        if self.rate_limit_delay < 0:
            raise ValueError("rate_limit_delay must be >= 0")

        if self.max_concurrent_requests < 1:
            raise ValueError("max_concurrent_requests must be >= 1")

        # Validate engine against registry (if registry is loaded)
        if self.registry and "engines" in self.registry:
            valid_engines = list(self.registry["engines"].keys())
            if self.engine not in valid_engines:
                raise ValueError(
                    f"engine must be one of {valid_engines}, got '{self.engine}'"
                )
        else:
            # Fallback validation if no registry
            valid_engines = ["playwright"]
            if self.engine not in valid_engines:
                raise ValueError(
                    f"engine must be one of {valid_engines}, got '{self.engine}'"
                )

        # Validate inspectors against registry (if registry is loaded)
        if self.registry and "inspectors" in self.registry:
            valid_inspectors = list(self.registry["inspectors"].keys())
            for inspector in self.inspectors:
                if inspector not in valid_inspectors:
                    raise ValueError(
                        f"inspector must be one of {valid_inspectors}, "
                        f"got '{inspector}'"
                    )
        else:
            # Fallback validation if no registry
            valid_inspectors = ["html_link", "javascript_link", "next_data"]
            for inspector in self.inspectors:
                if inspector not in valid_inspectors:
                    raise ValueError(
                        f"inspector must be one of {valid_inspectors}, "
                        f"got '{inspector}'"
                    )

    @classmethod
    def from_file(
        cls, config_path: Optional[str] = None, env_path: Optional[str] = None
    ) -> "ScoutConfig":
        """Load configuration from YAML file and .env file.

        Args:
            config_path: Path to YAML config file. Defaults to config/scout_config.yaml
            env_path: Path to .env file. Defaults to .env in current directory

        Returns:
            ScoutConfig instance with settings from files
        """
        # Default paths
        if config_path is None:
            config_path = "config/scout_config.yaml"
        if env_path is None:
            env_path = ".env"

        # Load YAML config (defaults)
        yaml_path = Path(config_path)
        if yaml_path.exists():
            with open(yaml_path, "r", encoding="utf-8") as f:
                yaml_config = yaml.safe_load(f) or {}
        else:
            yaml_config = {}

        # Always flatten to ensure all defaults are present
        config_data = cls._flatten_yaml(yaml_config)

        # Load .env overrides (if file exists)
        env_file_path = Path(env_path)
        if env_file_path.exists():
            load_dotenv(env_file_path)

        # Apply environment variable overrides
        config_data = cls._apply_env_overrides(config_data)

        # If no registry loaded, try to load from default config file
        if not config_data.get("registry"):
            default_yaml_path = Path("config/scout_config.yaml")
            if default_yaml_path.exists():
                with open(default_yaml_path, "r", encoding="utf-8") as f:
                    default_yaml = yaml.safe_load(f) or {}
                    config_data["registry"] = default_yaml.get("registry", {})

        # Create ScoutConfig instance
        return cls(**config_data)

    @staticmethod
    def _flatten_yaml(yaml_config: dict) -> dict:
        """Flatten nested YAML config to ScoutConfig parameters.

        Args:
            yaml_config: Nested YAML configuration

        Returns:
            Flat dictionary matching ScoutConfig parameters
        """
        return {
            "max_depth": yaml_config.get("discovery", {}).get("max_depth", 0),
            "follow_links": yaml_config.get("discovery", {}).get("follow_links", False),
            "rate_limit_delay": yaml_config.get("discovery", {}).get(
                "rate_limit_delay", 1.0
            ),
            "max_concurrent_requests": yaml_config.get("discovery", {}).get(
                "max_concurrent_requests", 5
            ),
            "output_dir": yaml_config.get("storage", {}).get(
                "output_dir", "./scout_output"
            ),
            "event_log_path": yaml_config.get("storage", {}).get(
                "event_log_path", "events.jsonl"
            ),
            "blob_store_path": yaml_config.get("storage", {}).get(
                "blob_store_path", "blobs"
            ),
            "engine": yaml_config.get("discovery", {}).get("engine", "playwright"),
            "inspectors": yaml_config.get("discovery", {}).get(
                "inspectors", ["html_link", "javascript_link", "next_data"]
            ),
            "enable_processor": yaml_config.get("filtering", {}).get(
                "enable_processor", True
            ),
            "processor_config": yaml_config.get("filtering", {}).get(
                "processor_config", "config/url_processor.yaml"
            ),
            "enable_classifier": yaml_config.get("filtering", {}).get(
                "enable_classifier", True
            ),
            "registry": yaml_config.get("registry", {}),
        }

    @staticmethod
    def _apply_env_overrides(config_data: dict) -> dict:
        """Apply environment variable overrides to config.

        Environment variables:
        - SCOUT_OUTPUT_DIR
        - SCOUT_EVENT_LOG_PATH
        - SCOUT_BLOB_STORE_PATH
        - SCOUT_ENGINE
        - SCOUT_INSPECTORS (comma-separated)
        - SCOUT_MAX_DEPTH
        - SCOUT_FOLLOW_LINKS
        - SCOUT_RATE_LIMIT_DELAY
        - SCOUT_MAX_CONCURRENT_REQUESTS
        - SCOUT_ENABLE_CLASSIFIER

        Args:
            config_data: Configuration dictionary

        Returns:
            Updated configuration with environment overrides
        """
        if os.getenv("SCOUT_OUTPUT_DIR"):
            config_data["output_dir"] = os.getenv("SCOUT_OUTPUT_DIR")

        if os.getenv("SCOUT_EVENT_LOG_PATH"):
            config_data["event_log_path"] = os.getenv("SCOUT_EVENT_LOG_PATH")

        if os.getenv("SCOUT_BLOB_STORE_PATH"):
            config_data["blob_store_path"] = os.getenv("SCOUT_BLOB_STORE_PATH")

        if os.getenv("SCOUT_ENGINE"):
            config_data["engine"] = os.getenv("SCOUT_ENGINE")

        if os.getenv("SCOUT_INSPECTORS"):
            # Parse comma-separated list
            inspectors_str = os.getenv("SCOUT_INSPECTORS", "")
            config_data["inspectors"] = [i.strip() for i in inspectors_str.split(",")]

        if os.getenv("SCOUT_MAX_DEPTH"):
            config_data["max_depth"] = int(os.getenv("SCOUT_MAX_DEPTH", "0"))

        if os.getenv("SCOUT_FOLLOW_LINKS"):
            value = os.getenv("SCOUT_FOLLOW_LINKS", "false").lower()
            config_data["follow_links"] = value in ("true", "1", "yes")

        if os.getenv("SCOUT_RATE_LIMIT_DELAY"):
            config_data["rate_limit_delay"] = float(
                os.getenv("SCOUT_RATE_LIMIT_DELAY", "1.0")
            )

        if os.getenv("SCOUT_MAX_CONCURRENT_REQUESTS"):
            config_data["max_concurrent_requests"] = int(
                os.getenv("SCOUT_MAX_CONCURRENT_REQUESTS", "5")
            )

        if os.getenv("SCOUT_ENABLE_CLASSIFIER"):
            value = os.getenv("SCOUT_ENABLE_CLASSIFIER", "true").lower()
            config_data["enable_classifier"] = value in ("true", "1", "yes")

        return config_data

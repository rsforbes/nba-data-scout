"""Unit tests for ScoutConfig.

Tests are organized by feature:
- TestScoutConfigDefaults: Default configuration values
- TestScoutConfigValidation: Configuration validation
- TestScoutConfigFromFile: File-based configuration loading
"""

import os
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def clean_env_vars():
    """Clean up SCOUT_* environment variables before each test."""
    # Store original values
    original_env = {}
    scout_vars = [k for k in os.environ if k.startswith("SCOUT_")]
    for key in scout_vars:
        original_env[key] = os.environ[key]
        del os.environ[key]

    yield

    # Restore original values
    for key in scout_vars:
        if key in original_env:
            os.environ[key] = original_env[key]
        elif key in os.environ:
            del os.environ[key]


class TestScoutConfigDefaults:
    """Test ScoutConfig default values from YAML."""

    def test_default_values_from_yaml(self):
        """ScoutConfig.from_file() loads defaults from YAML."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig.from_file()
        assert config.max_depth == 0
        assert config.follow_links is False
        assert config.output_dir is not None
        assert config.engine == "playwright"
        assert config.inspectors == ["html_link", "javascript_link", "next_data"]
        assert config.enable_classifier is True

    def test_custom_values(self):
        """ScoutConfig accepts custom values."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig(
            max_depth=2,
            follow_links=True,
            rate_limit_delay=0.0,
            max_concurrent_requests=5,
            output_dir="/tmp/test",
            event_log_path="events.jsonl",
            blob_store_path="blobs",
            engine="playwright",
            inspectors=["html_link"],
            enable_processor=True,
            processor_config="config/url_processor.yaml",
            enable_classifier=False,
            registry={"engines": {"playwright": "playwright_engine.PlaywrightEngine"}},
        )
        assert config.max_depth == 2
        assert config.follow_links is True
        assert config.output_dir == "/tmp/test"
        assert config.engine == "playwright"
        assert config.inspectors == ["html_link"]
        assert config.enable_classifier is False


class TestScoutConfigValidation:
    """Test ScoutConfig validation."""

    def test_validates_max_depth(self):
        """ScoutConfig validates max_depth >= 0."""
        from nba_data_scout.config import ScoutConfig

        with pytest.raises(ValueError, match="max_depth must be >= 0"):
            ScoutConfig(
                max_depth=-1,  # Invalid max_depth
                follow_links=False,
                rate_limit_delay=0.0,
                max_concurrent_requests=5,
                output_dir="./test",
                event_log_path="events.jsonl",
                blob_store_path="blobs",
                engine="playwright",
                inspectors=["html_link"],
                enable_processor=True,
                processor_config="config/url_processor.yaml",
                enable_classifier=True,
                registry={
                    "engines": {"playwright": "playwright_engine.PlaywrightEngine"}
                },
            )

    def test_validates_engine(self):
        """ScoutConfig validates engine name."""
        from nba_data_scout.config import ScoutConfig

        with pytest.raises(ValueError, match="engine must be one of"):
            ScoutConfig(
                max_depth=0,
                follow_links=False,
                rate_limit_delay=0.0,
                max_concurrent_requests=5,
                output_dir="./test",
                event_log_path="events.jsonl",
                blob_store_path="blobs",
                engine="invalid",  # Invalid engine
                inspectors=["html_link"],
                enable_processor=True,
                processor_config="config/url_processor.yaml",
                enable_classifier=True,
                registry={"engines": {}, "inspectors": {}},
            )

    def test_validates_inspectors(self):
        """ScoutConfig validates inspector names."""
        from nba_data_scout.config import ScoutConfig

        with pytest.raises(ValueError, match="inspector must be one of"):
            ScoutConfig(
                max_depth=0,
                follow_links=False,
                rate_limit_delay=0.0,
                max_concurrent_requests=5,
                output_dir="./test",
                event_log_path="events.jsonl",
                blob_store_path="blobs",
                engine="playwright",
                inspectors=["invalid"],  # Invalid inspector
                enable_processor=True,
                processor_config="config/url_processor.yaml",
                enable_classifier=True,
                registry={
                    "engines": {"playwright": "playwright_engine.PlaywrightEngine"},
                    "inspectors": {},
                },
            )


class TestScoutConfigFromFile:
    """Test ScoutConfig.from_file() method."""

    def test_loads_from_yaml(self, tmp_path):
        """from_file() loads configuration from YAML file."""
        from nba_data_scout.config import ScoutConfig

        # Create YAML config file
        config_file = tmp_path / "scout_config.yaml"
        config_file.write_text(
            """
discovery:
  engine: "playwright"
  inspectors:
    - "html_link"
    - "javascript_link"
  max_depth: 2
  follow_links: true

filtering:
  enable_classifier: false

storage:
  output_dir: "/tmp/yaml_test"
"""
        )

        config = ScoutConfig.from_file(
            config_path=str(config_file),
            env_path=str(tmp_path / ".env.nonexistent"),
        )

        assert config.engine == "playwright"
        assert config.inspectors == ["html_link", "javascript_link"]
        assert config.max_depth == 2
        assert config.follow_links is True
        assert config.enable_classifier is False
        assert config.output_dir == "/tmp/yaml_test"

    def test_env_file_overrides_yaml(self, tmp_path):
        """from_file() .env file overrides YAML config."""
        from nba_data_scout.config import ScoutConfig

        # Create YAML config file
        config_file = tmp_path / "scout_config.yaml"
        config_file.write_text(
            """
discovery:
  max_depth: 0
  follow_links: false

storage:
  output_dir: "/tmp/yaml_test"
"""
        )

        # Create .env file
        env_file = tmp_path / ".env"
        env_file.write_text(
            """
SCOUT_MAX_DEPTH=5
SCOUT_FOLLOW_LINKS=true
SCOUT_OUTPUT_DIR=/tmp/env_test
"""
        )

        config = ScoutConfig.from_file(
            config_path=str(config_file), env_path=str(env_file)
        )

        # .env should override YAML
        assert config.max_depth == 5
        assert config.follow_links is True
        assert config.output_dir == "/tmp/env_test"

    def test_environment_variables_override_all(self, tmp_path, monkeypatch):
        """from_file() environment variables override .env and YAML."""
        from nba_data_scout.config import ScoutConfig

        # Create YAML config file
        config_file = tmp_path / "scout_config.yaml"
        config_file.write_text(
            """
discovery:
  max_depth: 0

storage:
  output_dir: "/tmp/yaml_test"
"""
        )

        # Create .env file
        env_file = tmp_path / ".env"
        env_file.write_text(
            """
SCOUT_MAX_DEPTH=5
SCOUT_OUTPUT_DIR=/tmp/env_test
"""
        )

        # Set environment variables (highest priority)
        monkeypatch.setenv("SCOUT_MAX_DEPTH", "10")
        monkeypatch.setenv("SCOUT_OUTPUT_DIR", "/tmp/envvar_test")

        config = ScoutConfig.from_file(
            config_path=str(config_file), env_path=str(env_file)
        )

        # Environment variables should win
        assert config.max_depth == 10
        assert config.output_dir == "/tmp/envvar_test"

    def test_handles_missing_yaml_file(self, tmp_path):
        """from_file() handles missing YAML file gracefully."""
        from nba_data_scout.config import ScoutConfig

        config = ScoutConfig.from_file(
            config_path=str(tmp_path / "nonexistent.yaml"),
            env_path=str(tmp_path / ".env.nonexistent"),
        )

        # Should use defaults
        assert config.max_depth == 0
        assert config.follow_links is False
        assert config.engine == "playwright"

    def test_handles_missing_env_file(self, tmp_path):
        """from_file() handles missing .env file gracefully."""
        from nba_data_scout.config import ScoutConfig

        # Create YAML config file
        config_file = tmp_path / "scout_config.yaml"
        config_file.write_text(
            """
discovery:
  max_depth: 3

storage:
  output_dir: "/tmp/yaml_only"
"""
        )

        config = ScoutConfig.from_file(
            config_path=str(config_file),
            env_path=str(tmp_path / ".env.nonexistent"),
        )

        # Should load from YAML
        assert config.max_depth == 3
        assert config.output_dir == "/tmp/yaml_only"

    def test_uses_default_paths_when_none_provided(self, monkeypatch):
        """from_file() uses default paths when not specified."""
        # Change to a temp directory
        import tempfile

        from nba_data_scout.config import ScoutConfig

        with tempfile.TemporaryDirectory() as tmpdir:
            monkeypatch.chdir(tmpdir)

            # Create default config file
            config_dir = Path(tmpdir) / "config"
            config_dir.mkdir()
            config_file = config_dir / "scout_config.yaml"
            config_file.write_text(
                """
discovery:
  max_depth: 7
"""
            )

            config = ScoutConfig.from_file()

            # Should load from default path
            assert config.max_depth == 7

    def test_inspectors_from_env_comma_separated(self, tmp_path):
        """from_file() parses comma-separated inspectors from env."""
        from nba_data_scout.config import ScoutConfig

        # Create .env file
        env_file = tmp_path / ".env"
        env_file.write_text(
            """
SCOUT_INSPECTORS=html_link,next_data
"""
        )

        config = ScoutConfig.from_file(
            config_path=str(tmp_path / "nonexistent.yaml"), env_path=str(env_file)
        )

        assert config.inspectors == ["html_link", "next_data"]

    def test_boolean_parsing_true_from_env(self, tmp_path):
        """from_file() correctly parses true boolean values from env."""
        from nba_data_scout.config import ScoutConfig

        # Create .env file with various true boolean formats
        env_file = tmp_path / ".env"
        env_file.write_text(
            """
SCOUT_FOLLOW_LINKS=true
SCOUT_ENABLE_CLASSIFIER=1
"""
        )

        config = ScoutConfig.from_file(
            config_path=str(tmp_path / "nonexistent.yaml"), env_path=str(env_file)
        )

        assert config.follow_links is True
        assert config.enable_classifier is True

    def test_boolean_parsing_false_from_env(self, tmp_path):
        """from_file() correctly parses false boolean values from env."""
        from nba_data_scout.config import ScoutConfig

        # Create .env file with various false boolean formats
        env_file = tmp_path / ".env"
        env_file.write_text(
            """
SCOUT_FOLLOW_LINKS=false
SCOUT_ENABLE_CLASSIFIER=0
"""
        )

        config = ScoutConfig.from_file(
            config_path=str(tmp_path / "nonexistent.yaml"), env_path=str(env_file)
        )

        assert config.follow_links is False
        assert config.enable_classifier is False

    def test_validates_config_loaded_from_file(self, tmp_path):
        """from_file() validates configuration loaded from files."""
        from nba_data_scout.config import ScoutConfig

        # Create YAML with invalid engine
        config_file = tmp_path / "scout_config.yaml"
        config_file.write_text(
            """
discovery:
  engine: "invalid_engine"
"""
        )

        with pytest.raises(ValueError, match="engine must be one of"):
            ScoutConfig.from_file(
                config_path=str(config_file),
                env_path=str(tmp_path / ".env.nonexistent"),
            )

    def test_precedence_order(self, tmp_path, monkeypatch):
        """from_file() respects precedence: env vars > .env > YAML."""
        from nba_data_scout.config import ScoutConfig

        # Create YAML config file (lowest priority)
        config_file = tmp_path / "scout_config.yaml"
        config_file.write_text(
            """
discovery:
  max_depth: 1
  follow_links: false

filtering:
  enable_classifier: true

storage:
  output_dir: "/tmp/yaml"
"""
        )

        # Create .env file (middle priority)
        env_file = tmp_path / ".env"
        env_file.write_text(
            """
SCOUT_MAX_DEPTH=2
SCOUT_FOLLOW_LINKS=true
"""
        )

        # Set environment variable (highest priority)
        monkeypatch.setenv("SCOUT_MAX_DEPTH", "3")

        config = ScoutConfig.from_file(
            config_path=str(config_file), env_path=str(env_file)
        )

        # max_depth: env var wins (3)
        assert config.max_depth == 3
        # follow_links: .env wins (true), YAML has false
        assert config.follow_links is True
        # enable_classifier: YAML wins (true), no overrides
        assert config.enable_classifier is True
        # output_dir: YAML wins (/tmp/yaml), no overrides
        assert config.output_dir == "/tmp/yaml"

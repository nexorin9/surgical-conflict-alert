"""
Configuration Loader for time window DSL.

Loads JSON configuration defining time window thresholds per surgery type.
"""

import json
import logging
from typing import Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigLoader:
    """
    Loads and validates time window configuration.

    Configuration format (JSON DSL):
    {
        "default": 30,
        "腹腔镜": 30,
        "开放手术": 45,
        "微创手术": 25,
        ...
    }

    Keys are surgery types, values are time window thresholds in minutes.
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize ConfigLoader.

        Args:
            config_path: Path to JSON config file. If None, uses default config.
        """
        self._config: Dict[str, int] = {}
        self._config_path = config_path

        if config_path:
            self.load_config(config_path)
        else:
            # Default configuration
            self._config = {
                "default": 30,
                "腹腔镜": 30,
                "开放手术": 45,
                "微创手术": 25,
                "神经外科": 40,
                "骨科": 35,
                "眼科": 20,
                "整形科": 30
            }

    @property
    def config(self) -> Dict[str, int]:
        """Get configuration dictionary."""
        return self._config.copy()

    def load_config(self, config_path: str) -> Dict[str, int]:
        """
        Load configuration from JSON file.

        Args:
            config_path: Path to JSON config file

        Returns:
            Configuration dictionary

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config has invalid format
        """
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(path, 'r', encoding='utf-8') as f:
            raw_config = json.load(f)

        # Validate config
        validated = self._validate_config(raw_config)
        self._config = validated
        self._config_path = config_path

        logger.info(f"Loaded time window config from {config_path}: {validated}")
        return validated

    def _validate_config(self, raw_config: Dict) -> Dict[str, int]:
        """
        Validate and normalize configuration.

        Args:
            raw_config: Raw configuration dictionary

        Returns:
            Validated configuration

        Raises:
            ValueError: If configuration is invalid
        """
        if not isinstance(raw_config, dict):
            raise ValueError(f"Config must be a dictionary, got {type(raw_config)}")

        validated: Dict[str, int] = {}

        # Set default if not present
        if "default" in raw_config:
            default_val = raw_config["default"]
            if not isinstance(default_val, int) or default_val <= 0:
                raise ValueError(f"Default threshold must be positive int, got {default_val}")
            validated["default"] = default_val
        else:
            validated["default"] = 30  # Hardcoded default

        # Validate each surgery type
        for surgery_type, threshold in raw_config.items():
            if surgery_type == "default":
                continue

            if not isinstance(surgery_type, str) or not surgery_type.strip():
                raise ValueError(f"Surgery type must be non-empty string, got {surgery_type}")

            if not isinstance(threshold, int) or threshold <= 0:
                raise ValueError(
                    f"Threshold for '{surgery_type}' must be positive int, got {threshold}"
                )

            validated[surgery_type] = threshold

        return validated

    def get_time_window(self, surgery_type: str) -> int:
        """
        Get time window for a surgery type.

        Args:
            surgery_type: Name of surgery type

        Returns:
            Time window in minutes, falls back to default if not found
        """
        return self._config.get(surgery_type, self._config.get("default", 30))

    def to_dict(self) -> Dict[str, int]:
        """Convert config to dictionary."""
        return self._config.copy()


def load_config(config_path: str) -> Dict[str, int]:
    """
    Convenience function to load config from file.

    Args:
        config_path: Path to JSON config file

    Returns:
        Configuration dictionary
    """
    loader = ConfigLoader(config_path)
    return loader.config
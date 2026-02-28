"""retro_fusion.toml configuration loader."""

import tomllib
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "app": {
        "name": "BSML App",
    },
    "server": {
        "host": "127.0.0.1",
        "port": 5000,
        "debug": False,
    },
    "datasources": {},
}


def load_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load configuration from a retro_fusion.toml file.

    Falls back to DEFAULT_CONFIG for any missing keys.
    """
    config: dict[str, Any] = _deep_copy_dict(DEFAULT_CONFIG)

    if config_path is not None and config_path.exists():
        with open(config_path, "rb") as f:
            user_config: dict[str, Any] = tomllib.load(f)
        _deep_merge(config, user_config)

    return config


def _deep_copy_dict(d: dict[str, Any]) -> dict[str, Any]:
    """Deep-copy a nested dict (values assumed to be primitives or dicts)."""
    result: dict[str, Any] = {}
    for key, value in d.items():
        if isinstance(value, dict):
            result[key] = _deep_copy_dict(value)
        else:
            result[key] = value
    return result


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> None:
    """Merge override into base, recursively for nested dicts."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value

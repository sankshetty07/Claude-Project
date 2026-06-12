"""
config_manager.py — Simple JSON config for app settings and API keys.
"""

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).parent.parent / "config.json"


def _load() -> dict:
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open("r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save(config: dict) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)


def get_serpapi_key() -> str:
    return _load().get("serpapi_key", "")


def set_serpapi_key(key: str) -> None:
    config = _load()
    config["serpapi_key"] = key.strip()
    _save(config)

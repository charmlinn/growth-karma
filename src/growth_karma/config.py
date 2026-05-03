from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG: dict[str, Any] = {
    "database_path": "data/karma.sqlite",
    "scan": {
        "interval_minutes": 20,
        "max_items_per_source": 8,
        "max_hn_comment_depth": 2,
        "max_hn_comments_per_story": 3,
    },
    "profile": {"expertise": []},
    "reddit": {"enabled": False, "listing": "new", "subreddits": [], "keywords": []},
    "hackernews": {"enabled": True, "feeds": ["askstories"], "keywords": []},
}


def load_dotenv(path: str | Path = ".env") -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: str | Path = "config.yaml") -> dict[str, Any]:
    load_dotenv()
    config_path = Path(path)
    if config_path.exists():
        loaded = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    else:
        loaded = {}
    return _deep_merge(DEFAULT_CONFIG, loaded)


def database_path(config: dict[str, Any]) -> Path:
    path = Path(config.get("database_path") or DEFAULT_CONFIG["database_path"])
    path.parent.mkdir(parents=True, exist_ok=True)
    return path

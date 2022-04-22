"""small helpers shared across modules."""
import logging
import os
from typing import Any, Dict

import yaml


def setup_logging(level: str = "INFO") -> logging.Logger:
    """configure root logger with a simple format."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("anomaly")


def load_config(path: str) -> Dict[str, Any]:
    """load yaml config from disk. raises if missing."""
    if not os.path.exists(path):
        raise FileNotFoundError("config not found: " + path)
    with open(path, "r") as f:
        return yaml.safe_load(f)


def env_or(key: str, default: str) -> str:
    val = os.environ.get(key, "")
    return val if val else default


def deep_get(d: Dict[str, Any], path: str, default: Any = None) -> Any:
    """fetch a nested config value via dotted path, e.g. 'kafka.topic'."""
    cur: Any = d
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur

"""model loading helpers shared by consumer + api."""
import logging
import os
import pickle
from typing import Any

log = logging.getLogger("anomaly.loader")


class ModelLoadError(RuntimeError):
    pass


def load_pickle(path: str) -> Any:
    if not os.path.exists(path):
        raise ModelLoadError(f"model file missing: {path}")
    try:
        with open(path, "rb") as f:
            return pickle.load(f)
    except (pickle.UnpicklingError, EOFError) as exc:
        raise ModelLoadError(f"failed to unpickle {path}: {exc}") from exc

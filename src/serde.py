"""kafka payload serialization helpers.

we keep things simple: json over utf-8. avro/protobuf would be the right move
when the schema stabilizes; for now json is fine for prototype-stage work.
"""
import json
from typing import Any, Dict


def serialize_event(event: Dict[str, Any]) -> bytes:
    return json.dumps(event, separators=(",", ":")).encode("utf-8")


def deserialize_event(blob: bytes) -> Dict[str, Any]:
    return json.loads(blob.decode("utf-8"))


def serialize_key(key: Any) -> bytes:
    return str(key).encode("utf-8")

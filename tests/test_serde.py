from src.serde import deserialize_event, serialize_event, serialize_key


def test_roundtrip():
    e = {"a": 1, "b": "x", "c": 3.5}
    blob = serialize_event(e)
    out = deserialize_event(blob)
    assert out == e


def test_serialize_key():
    assert serialize_key(42) == b"42"
    assert serialize_key("u-7") == b"u-7"

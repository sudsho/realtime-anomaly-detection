"""kafka producer that streams synthetic transactions."""
import argparse
import time

try:  # kafka-python is optional; the offline smoke never imports a broker.
    from kafka import KafkaProducer
except ImportError:  # pragma: no cover - exercised only without kafka installed
    KafkaProducer = None

from data.synthetic import stream
from src.serde import serialize_event, serialize_key
from src.utils import load_config, setup_logging


def build_producer(bootstrap: str, client_id: str) -> "KafkaProducer":
    if KafkaProducer is None:
        raise RuntimeError(
            "kafka-python is not installed. Install it to talk to a real broker, "
            "or run the offline path: python scripts/smoke.py"
        )
    return KafkaProducer(
        bootstrap_servers=bootstrap,
        client_id=client_id,
        value_serializer=serialize_event,
        key_serializer=serialize_key,
        acks="all",
        linger_ms=5,
    )


def run(config_path: str, rate_override: int = 0, max_events: int = 0) -> None:
    log = setup_logging()
    cfg = load_config(config_path)

    producer = build_producer(
        cfg["kafka"]["bootstrap_servers"],
        cfg["kafka"]["client_id"],
    )
    topic = cfg["kafka"]["topic"]
    rate = rate_override or cfg["producer"]["events_per_second"]
    sleep = 1.0 / max(rate, 1)

    src = stream(
        num_users=cfg["producer"]["num_users"],
        anomaly_rate=cfg["producer"]["anomaly_rate"],
        seed=cfg["producer"].get("seed"),
    )

    log.info("producing to %s @ %d ev/s", topic, rate)
    sent = 0
    for event in src:
        producer.send(topic, key=event["user_id"], value=event)
        sent += 1
        if sent % 200 == 0:
            log.info("sent=%d", sent)
        if max_events and sent >= max_events:
            break
        time.sleep(sleep)
    producer.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/default.yaml")
    p.add_argument("--rate", type=int, default=0, help="override events per second")
    p.add_argument("--max-events", type=int, default=0, help="stop after N events; 0 = forever")
    args = p.parse_args()
    run(args.config, args.rate, args.max_events)

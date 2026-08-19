"""kafka consumer that scores events and pushes alerts."""
import argparse
import time

try:  # kafka-python is optional; the offline smoke never imports a broker.
    from kafka import KafkaConsumer
except ImportError:  # pragma: no cover - exercised only without kafka installed
    KafkaConsumer = None

from src import metrics
from src.alert import WebhookAlerter
from src.loader import load_pickle
from src.score import score_event
from src.serde import deserialize_event
from src.utils import load_config, setup_logging


def build_consumer(cfg: dict) -> "KafkaConsumer":
    if KafkaConsumer is None:
        raise RuntimeError(
            "kafka-python is not installed. Install it to talk to a real broker, "
            "or run the offline path: python scripts/smoke.py"
        )
    return KafkaConsumer(
        cfg["kafka"]["topic"],
        bootstrap_servers=cfg["kafka"]["bootstrap_servers"],
        group_id=cfg["kafka"]["group_id"],
        client_id=cfg["kafka"]["client_id"] + "-consumer",
        auto_offset_reset=cfg["kafka"]["auto_offset_reset"],
        value_deserializer=deserialize_event,
        enable_auto_commit=True,
    )


def handle_event(event, model, feature_names, threshold, alerter, log) -> None:
    """score one event, push metrics, fire alert if threshold crossed."""
    t0 = time.time()
    s = score_event(model, event, feature_names)
    dt = time.time() - t0

    metrics.EVENTS_TOTAL.inc()
    metrics.SCORE_GAUGE.set(s)
    metrics.SCORE_HIST.observe(s)
    metrics.LATENCY_SECONDS.observe(dt)

    if s >= threshold:
        metrics.ANOMALIES_TOTAL.inc()
        ok = alerter.send(event, s)
        metrics.ALERTS_SENT.labels(status="ok" if ok else "err").inc()
        log.info(
            "ANOMALY user=%s amt=%.2f score=%.3f",
            event.get("user_id"),
            event.get("amount", 0.0),
            s,
        )


def run(config_path: str, model_path: str = "models/ensemble.pkl") -> None:
    log = setup_logging()
    cfg = load_config(config_path)

    model = load_pickle(model_path)
    log.info("loaded model -> %s", model_path)

    metrics.serve(cfg["prometheus"]["port"])
    log.info("prom on :%d", cfg["prometheus"]["port"])

    alerter = WebhookAlerter(
        url=cfg["alerts"]["webhook_url"],
        enabled=cfg["alerts"]["enabled"],
    )

    # earlier the threshold was at scoring.threshold (raw IF score). switched
    # to alerts.min_score which is in the [0,1] ensemble band.
    threshold = float(cfg["alerts"]["min_score"])
    feature_names = cfg["model"]["features"]

    consumer = build_consumer(cfg)
    log.info("consuming from %s", cfg["kafka"]["topic"])

    for msg in consumer:
        try:
            handle_event(msg.value, model, feature_names, threshold, alerter, log)
        except Exception as exc:
            log.exception("scoring error: %s", exc)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--config", default="configs/default.yaml")
    p.add_argument("--model", default="models/ensemble.pkl")
    args = p.parse_args()
    run(args.config, args.model)

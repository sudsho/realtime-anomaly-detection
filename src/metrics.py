"""prometheus metrics for the streaming pipeline."""
from prometheus_client import Counter, Gauge, Histogram, start_http_server

EVENTS_TOTAL = Counter(
    "anomaly_events_total",
    "events received by the consumer",
)

ANOMALIES_TOTAL = Counter(
    "anomaly_detected_total",
    "events flagged as anomalies",
)

ALERTS_SENT = Counter(
    "anomaly_alerts_sent_total",
    "alerts pushed to webhook",
    ["status"],
)

SCORE_GAUGE = Gauge(
    "anomaly_last_score",
    "score of the most recent event",
)

SCORE_HIST = Histogram(
    "anomaly_score_distribution",
    "ensemble score distribution",
    buckets=(0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)

LATENCY_SECONDS = Histogram(
    "anomaly_score_latency_seconds",
    "wall time per scored event",
    buckets=(0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
)


def serve(port: int) -> None:
    """start the /metrics http endpoint in a background thread."""
    start_http_server(port)

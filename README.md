# realtime-anomaly-detection

Streaming anomaly detection on a transaction event bus.

WIP. Goal is to wire Kafka producers/consumers to an ensemble (Isolation Forest +
LOF + One-Class SVM) and surface alerts via a webhook plus a Grafana dashboard.

Stack: kafka-python, scikit-learn, FastAPI, prometheus-client, Grafana.

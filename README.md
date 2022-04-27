# realtime-anomaly-detection

Streaming anomaly detection on a transaction event bus. Kafka producer
publishes synthetic transactions, a consumer scores each event with an
ensemble of three unsupervised models, Prometheus scrapes the consumer +
the FastAPI service, and Grafana renders rates / latency / score histograms.
A webhook fires on every event whose ensemble score crosses the threshold.

## Problem

A payments processor needs to flag suspicious transactions in near real time.
Rule-based filters are brittle and noisy. We want an unsupervised model that
scores each event as it lands and pushes a high-confidence alert to an on-call
webhook within a few hundred milliseconds of the event being produced.

## Dataset

By default the producer generates synthetic events: per-user profiles with
home location, average amount, and active hours. A configurable fraction of
events are planted as anomalies (large amount, far from home, late hour,
high merchant risk). The same code path can ingest a public network-traffic
dataset (e.g. KDDCup99-style csv) by pointing `--csv` at it during training.

## Approach

- Producer publishes JSON events to the `transactions` topic at
  `producer.events_per_second` (default 50 ev/s, 2% planted anomalies).
- Consumer subscribes, extracts numeric features per event, runs them
  through an ensemble (Isolation Forest + LOF with `novelty=True`
  + One-Class SVM) and emits an alert when the weighted score crosses
  `alerts.min_score`.
- FastAPI service exposes `/score`, `/score/batch`, `/metrics`, `/health`.
- prometheus_client gauges and counters are scraped by Prometheus, and Grafana
  renders event rate, anomaly rate, scoring latency, and feature histograms.
- Webhook delivery has bounded retries with exponential backoff; failures
  are surfaced via `anomaly_alerts_sent_total{status="err"}`.

## Architecture

```
producer.py --> [kafka topic: transactions] --> consumer.py
                                                  |
                                                  +--> ensemble.score()
                                                  +--> prometheus_client gauges
                                                  +--> webhook (alert.py) on threshold

api/main.py --> /score (sync FastAPI), /score/batch, /metrics, /health

prometheus --> scrapes consumer:9100 + api:8000/metrics
grafana    --> reads prometheus, renders dashboards/anomaly.json
```

## Stack

Python 3.9, kafka-python 2.0.2, scikit-learn 1.0.2, FastAPI 0.75.1,
pydantic 1.9, prometheus-client 0.14, Prometheus 2.34, Grafana 8.4.

## Setup

```bash
pip install -r requirements.txt
make train                       # offline fit -> models/ensemble.pkl
make up                          # docker-compose: kafka + prom + grafana
make run-producer                # publish events
make api                         # local FastAPI on :8000
```

Grafana lives at http://localhost:3000 (admin / admin) and is provisioned
with the `Streaming Anomaly Detection` dashboard automatically.

## Config

`configs/default.yaml` is the canonical config. Override per environment with
`configs/dev.yaml` or `configs/prod.yaml`. Pass `--config` to any module.

## Tests

```bash
make test
```

unit tests for features, score, model, alerter, eval, serde, synthetic
generator, producer (with mocked Kafka), and the FastAPI endpoints (via
fastapi.testclient).

## Layout

```
.
+-- src/
|   +-- producer.py        # kafka producer of synthetic transactions
|   +-- consumer.py        # subscribes, scores, alerts
|   +-- model.py           # IsolationForest + LOF + OCSVM ensemble
|   +-- features.py        # derived columns + matrix builder
|   +-- score.py           # event -> matrix -> score
|   +-- train.py           # offline fit
|   +-- alert.py           # webhook poster with retries
|   +-- metrics.py         # prometheus_client gauges/counters
|   +-- loader.py          # pickle load helper
|   +-- serde.py           # json (de)serialization
|   +-- eval.py            # confusion / p-r-f1
|   +-- run_local.py       # local end-to-end runner
|   +-- api/main.py        # FastAPI service
+-- monitoring/
|   +-- docker-compose.yml # kafka, prom, grafana, api, consumer
|   +-- prometheus/        # scrape config
|   +-- grafana/           # provisioning + dashboard json
+-- data/                  # synthetic generator + example csv
+-- configs/               # default.yaml, dev.yaml
+-- tests/                 # pytest suite
+-- notebooks/eda.ipynb    # 2D decision boundary, score hist
+-- ci/test.yml.example    # example CI workflow (not enabled)
+-- Dockerfile             # consumer + api image
+-- Makefile
```

## License

MIT.

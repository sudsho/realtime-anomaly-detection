# realtime-anomaly-detection

Prototype streaming anomaly detection on a transaction event bus. A Kafka
producer publishes synthetic transactions, a consumer scores each event with an
ensemble of three unsupervised sklearn models, prometheus_client exposes
counters and gauges, and a webhook fires when the ensemble score crosses a
configured threshold. Grafana / Prometheus configs are included as a starting
point.

This is a hobby / learning project, not a production system. See "Known
limitations" below before running it.

## Quick start (runs offline)

No Kafka broker, no Docker, no network, CPU only. `scripts/smoke.py` swaps the
Kafka producer/consumer for an in-memory bus: it fits the ensemble on a
normal-only warmup window, produces a deterministic test window of synthetic
transactions (normal traffic plus planted anomalies) onto an in-memory queue,
then drains it one event at a time through the same scoring path the Kafka
consumer uses, and reports precision / recall / F1 against the planted labels.

```bash
pip install -r requirements.txt   # or just: scikit-learn numpy pandas PyYAML
python scripts/smoke.py           # same as: make smoke
```

Real output on a clean checkout (Python 3.11, scikit-learn 1.8, numpy 2.4):

```
realtime-anomaly-detection :: offline smoke (in-memory bus, no broker)
config=configs/default.yaml  warmup=3000  test=2000  threshold=0.6

[fit] warmup events=3000 normal-only rows=2953
[fit] ensemble fit on shape=(2953, 6) weights={'iforest': 0.45, 'lof': 0.35, 'ocsvm': 0.2}
[stream] produced 2000 events onto in-memory bus
[stream] consumed 2000 events, flagged 47

=== results ===
planted anomalies : 47
score mean        : normal=0.540 anomaly=0.747
confusion         : {'tp': 47, 'fp': 0, 'tn': 1953, 'fn': 0}
precision         : 1.000
recall            : 1.000
f1                : 1.000
false-positive rate: 0.0000

SMOKE PASS
```

All 47 planted anomalies are caught with zero false positives on this
synthetic stream. The tests also run offline (`kafka-python` is optional and
guarded behind an import check):

```bash
python -m pytest -q
# 32 passed
```

What still needs real infrastructure (not covered by the offline smoke):
`make run-producer` / `make run-consumer` need a Kafka broker on `:9092`
(`kafka-python` installed); `make up` needs Docker for the
Prometheus / Grafana / Kafka stack; `make api` needs `uvicorn` + `fastapi`.

## Dataset

By default the producer generates synthetic events: per-user profiles with a
home location and average amount. A configurable fraction of events are
planted as anomalies via inflated `amount`, `merchant_risk`,
`distance_from_home` and `velocity_5min`. The same code path can ingest a csv
by pointing `--csv` at it during training.

## Approach

- Producer publishes JSON events to the `transactions` topic at
  `producer.events_per_second` (default 50 ev/s, 2% planted anomalies).
- Consumer subscribes, extracts numeric features per event, runs them
  through an ensemble (Isolation Forest + LOF with `novelty=True`
  + One-Class SVM) and emits an alert when the weighted score crosses
  `alerts.min_score`.
- FastAPI service exposes `/score`, `/score/batch`, `/metrics`, `/health`.
- prometheus_client gauges and counters are exposed for scraping.
- Webhook delivery has bounded retries with exponential backoff.

## Architecture

```
producer.py --> [kafka topic: transactions] --> consumer.py
                                                  |
                                                  +--> ensemble.score()
                                                  +--> prometheus_client gauges
                                                  +--> webhook (alert.py) on threshold

api/main.py --> /score (sync FastAPI), /score/batch, /metrics, /health
```

## Stack

Python 3.9, kafka-python 2.0.2, scikit-learn 1.0.2, FastAPI 0.75.1,
pydantic 1.9, prometheus-client 0.14.

## Setup

```bash
pip install -r requirements.txt
make train                       # offline fit -> models/ensemble.pkl
make run-producer                # publish events (needs a broker on :9092)
make api                         # local FastAPI on :8000
```

`make up` starts a `monitoring/docker-compose.yml` stack (Zookeeper, Kafka,
Prometheus, Grafana). It is a rough starting point and needs work before it
runs end to end (see "Known limitations").

## Config

`configs/default.yaml` is the canonical config. `configs/dev.yaml` and
`configs/prod.yaml` override per environment. Pass `--config` to any module.

## Tests

The `tests/` directory has pytest suites for `features`, `score`, `model`,
`eval`, `serde`, `synthetic`, `producer`, `alert`, and `api`. They all run
offline and pass on a clean checkout (`python -m pytest -q` reports
`32 passed`); no broker and no fitted model on disk are required. The producer
test mocks the Kafka client and the api tests inject a fitted ensemble into
app state.

## Known limitations

Being honest about the state of this repo so nobody wastes time:

- The `hour` feature is derived from wall-clock time at event generation, so
  every event in a single run shares one hour value. `StandardScaler` sees a
  zero-variance column and any hour difference between training time and
  serving time shifts the score and drives up false positives. Do not rely on
  the detector across hour boundaries without redesigning the feature.
- The three ensemble members are combined through a single uncalibrated
  sigmoid. The OneClassSVM branch saturates near zero and contributes almost
  no signal while dominating latency; the compressed score band means the
  shipped `alerts.min_score: 0.6` under-flags on the synthetic data.
- `make up` is not a one-shot end-to-end demo. The compose file does not mount
  a model into the consumer container, so the consumer crash-loops until you
  supply one; and the containerized consumer reads `bootstrap_servers` from
  yaml only (env var override is not wired up).
- The synthetic generator plants anomalies only in `amount`,
  `merchant_risk`, `distance_from_home` and `velocity_5min`; it does not
  plant unusual hours despite the README history suggesting otherwise.
- No benchmark or accuracy numbers are checked in.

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
|   +-- docker-compose.yml # kafka, prom, grafana, api, consumer (see caveats)
|   +-- prometheus/        # scrape config
|   +-- grafana/           # provisioning + dashboard json
+-- data/                  # synthetic generator + example csv
+-- configs/               # default.yaml, dev.yaml, prod.yaml
+-- tests/                 # pytest suite
+-- notebooks/eda.ipynb    # 2D decision boundary, score hist
+-- ci/test.yml.example    # example CI workflow (not enabled)
+-- Dockerfile             # consumer + api image
+-- Makefile
```

## License

MIT.

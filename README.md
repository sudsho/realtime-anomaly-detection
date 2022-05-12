# realtime-anomaly-detection

Prototype streaming anomaly detection on a transaction event bus. A Kafka
producer publishes synthetic transactions, a consumer scores each event with an
ensemble of three unsupervised sklearn models, prometheus_client exposes
counters and gauges, and a webhook fires when the ensemble score crosses a
configured threshold. Grafana / Prometheus configs are included as a starting
point.

This is a hobby / learning project, not a production system. See "Known
limitations" below before running it.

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
`eval`, `serde`, `synthetic`, and `producer`. Some suites require a fitted
model on disk (run `make train` first). A few tests are known-broken; see
"Known limitations".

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
- `make test` does not pass on a clean checkout. A few tests require a fitted
  model on disk, and `tests/test_alert.py::test_recovers_on_second_attempt`
  has a broken monkeypatch.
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

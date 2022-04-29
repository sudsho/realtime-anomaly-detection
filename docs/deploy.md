# Deploy

The repo ships a `monitoring/docker-compose.yml` that brings up Zookeeper,
Kafka, Prometheus, Grafana, the consumer, and the FastAPI service in one
shot. For a real environment you would replace the single-node Kafka with a
managed broker (MSK / Confluent Cloud) and point `kafka.bootstrap_servers`
at it.

## Steps

1. Build the image:
   ```
   docker build -t realtime-anomaly:latest .
   ```
2. Train an offline model so the consumer + api have something to load.
   ```
   make train
   ```
3. Start the stack:
   ```
   make up
   ```
4. Open Grafana at http://localhost:3000 (admin / admin) and look at the
   provisioned dashboard `Streaming Anomaly Detection`.
5. In another shell, run the producer to feed the consumer:
   ```
   make run-producer
   ```
6. Watch event rate, anomaly rate and p95 latency rise on Grafana.

## Notes

- The consumer reads `KAFKA_BOOTSTRAP` from the env when set, otherwise from
  `configs/default.yaml`.
- The API picks up `ANOMALY_CONFIG` and `ANOMALY_MODEL` from env vars.
- Webhook delivery has bounded retries; failures are exposed as
  `anomaly_alerts_sent_total{status="err"}`.
- For multi-broker fault tolerance, set `KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR`
  to >= 3 in compose and add more broker services. Out of scope for this repo.

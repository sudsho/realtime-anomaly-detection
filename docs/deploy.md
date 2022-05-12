# Deploy

The repo ships a `monitoring/docker-compose.yml` starter that brings up
Zookeeper, Kafka, Prometheus, Grafana, the consumer and the FastAPI service.
It is not a one-shot end-to-end demo; see caveats at the bottom.

## Steps

1. Build the image:
   ```
   docker build -t realtime-anomaly:latest .
   ```
2. Train an offline model so the consumer and api have something to load.
   ```
   make train
   ```
3. Start the stack:
   ```
   make up
   ```
4. Open Grafana at http://localhost:3000 (admin / admin) and open the
   `Streaming Anomaly Detection` dashboard.
5. In another shell, run the producer to feed the consumer:
   ```
   make run-producer
   ```

## Notes and caveats

- The consumer reads `kafka.bootstrap_servers` from `configs/default.yaml`.
  No env-var override is wired up in the current code.
- The API picks up `ANOMALY_CONFIG` and `ANOMALY_MODEL` from env vars.
- Webhook delivery has bounded retries; failures are exposed as
  `anomaly_alerts_sent_total{status="err"}`.
- The compose file does not mount `models/ensemble.pkl` into the consumer
  container, so the consumer container will crash-loop on `ModelLoadError`
  until you either add a bind mount or bake a model into the image.
- For multi-broker fault tolerance, set `KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR`
  to >= 3 in compose and add more broker services. Out of scope for this repo.

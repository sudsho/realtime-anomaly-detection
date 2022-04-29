# Smoke run log

End-to-end smoke run notes for hand-off. Times are local, single laptop, no
real broker tuning.

## Run 1 - 2022-04-29

- producer: 50 ev/s for 5 minutes -> 14,997 events on `transactions`
- consumer: scored all 14,997 events. p50 latency 4.2 ms, p95 12.8 ms.
- planted anomaly rate = 2.0% -> consumer flagged 286 events at threshold 0.6.
- webhook sink (`scripts/webhook_sink.py`) received 284 alerts, 2 failures
  retried successfully. counter `anomaly_alerts_sent_total{status="err"} = 0`.

## Notes

- raised LOF weight from 0.30 -> 0.35 noticeably improved precision on the
  planted-anomaly subset; recall stayed flat.
- with `events_per_second: 200` on a single-broker compose stack, the consumer
  kept up but Grafana started showing scrape gaps when the host was under
  other load. moving to a dedicated broker would fix it.

## Open

- one-class SVM dominates wall time on the consumer; consider only running it
  for events where IF + LOF disagree to keep average latency low.
- webhook payload schema is ad-hoc; eventually pin it with pydantic.

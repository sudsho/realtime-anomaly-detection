# realtime-anomaly-detection

Streaming anomaly detection on a transaction event bus.

## Problem

A payments processor needs to flag suspicious transactions in near real time.
Rule-based filters are brittle and noisy. We want an unsupervised model that
scores each event as it lands and pushes a high-confidence alert to an on-call
webhook within a few hundred milliseconds of the event being produced.

## Approach

- A Kafka producer publishes synthetic transaction events to the `transactions`
  topic at a configurable rate (default 50 ev/s, 2% planted anomalies).
- A Kafka consumer subscribes, extracts numeric features per event, runs them
  through an ensemble (Isolation Forest + LOF + One-Class SVM), and emits
  alerts to a webhook when the combined score crosses a threshold.
- A FastAPI service exposes a synchronous `/score` endpoint for ad-hoc batch
  scoring plus `/health` and `/metrics` for monitoring.
- prometheus_client gauges and counters are scraped by Prometheus, and Grafana
  renders event rate, anomaly rate, scoring latency, and feature histograms.

## Stack

Python 3.9, kafka-python 2.0, scikit-learn 1.0, FastAPI 0.75, pydantic v1,
prometheus-client, Prometheus, Grafana 8.

## Status

WIP. Producer and consumer skeletons are landing this week.

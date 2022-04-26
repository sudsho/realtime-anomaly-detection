"""producer test with kafka client mocked."""
from unittest.mock import patch

from src import producer


class FakeKafkaProducer:
    def __init__(self, *args, **kwargs):
        self.sent = []

    def send(self, topic, key=None, value=None):
        self.sent.append((topic, key, value))

    def flush(self):
        return None


def test_producer_runs_with_max_events(tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text(
        """
kafka:
  bootstrap_servers: "x:1"
  topic: "t"
  alerts_topic: "a"
  group_id: "g"
  client_id: "c"
  auto_offset_reset: "latest"
producer:
  events_per_second: 1000
  anomaly_rate: 0.1
  num_users: 10
  seed: 1
""",
        encoding="utf-8",
    )
    fake = FakeKafkaProducer()
    with patch("src.producer.KafkaProducer", return_value=fake), \
         patch("src.producer.time.sleep", return_value=None):
        producer.run(str(cfg), rate_override=10000, max_events=5)
    assert len(fake.sent) == 5
    topic, key, value = fake.sent[0]
    assert topic == "t"
    assert "amount" in value

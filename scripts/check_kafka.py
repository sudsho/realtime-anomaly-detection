"""poke kafka to confirm a broker is reachable and the topic exists."""
import argparse
import sys

from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError


def main(bootstrap: str, topic: str, partitions: int = 1, replication: int = 1) -> int:
    try:
        admin = KafkaAdminClient(bootstrap_servers=bootstrap, client_id="health-check")
    except Exception as e:
        print(f"failed to connect to {bootstrap}: {e}", file=sys.stderr)
        return 2
    try:
        admin.create_topics([NewTopic(name=topic, num_partitions=partitions, replication_factor=replication)])
        print(f"created topic: {topic}")
    except TopicAlreadyExistsError:
        print(f"topic exists: {topic}")
    finally:
        admin.close()
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--bootstrap", default="localhost:9092")
    p.add_argument("--topic", default="transactions")
    sys.exit(main(**vars(p.parse_args())))

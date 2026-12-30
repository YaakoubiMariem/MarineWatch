"""Publish explicitly synthetic NOAA-shaped events to a dedicated Kafka topic."""
import json
import os
import time
import uuid
from datetime import datetime, timezone, timedelta

from kafka import KafkaProducer

bootstrap = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
topic = os.getenv("KAFKA_TOPIC", "noaa-42001-simulated")
interval = max(2, int(os.getenv("SIMULATOR_INTERVAL_SECONDS", "10")))
producer = KafkaProducer(bootstrap_servers=bootstrap, acks="all", retries=10,
                         key_serializer=lambda value: value.encode("utf-8"),
                         value_serializer=lambda value: json.dumps(value).encode("utf-8"))
sequence = 0
run_id = uuid.uuid4().hex
while True:
    observed = datetime.now(timezone.utc)
    payload = {
        "source_type": "simulation",
        "simulation_run_id": run_id,
        "station_id": "42001",
        "timestamp": observed.isoformat().replace("+00:00", "Z"),
        "WTMP": "27.0" if sequence % 6 else "34.0",
        "WSPD": "8.0",
        "sequence": sequence,
        "simulated": True,
    }
    producer.send(topic, key="simulation-42001", value=payload).get(timeout=30)
    producer.flush()
    print("published simulated event sequence={} topic={}".format(sequence, topic), flush=True)
    sequence += 1
    time.sleep(interval)

"""Commit each Kafka offset only after its idempotent Cassandra write succeeds."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from cassandra.cluster import Cluster
from kafka import KafkaConsumer, TopicPartition
from kafka.structs import OffsetAndMetadata

STATE_DIR = Path(os.getenv("MARINEWATCH_STATE_DIR", "/opt/marinewatch/state"))
STATUS = STATE_DIR / "noaa42001_consumer_status.json"


def connect(hosts: list[str]):
    cluster = Cluster(hosts, connect_timeout=5)
    session = cluster.connect()
    session.execute("CREATE KEYSPACE IF NOT EXISTS marinewatch WITH replication = {'class':'SimpleStrategy','replication_factor':1}")
    session.execute("CREATE TABLE IF NOT EXISTS marinewatch.noaa_42001 (station_id text, observed_at timestamp, payload text, PRIMARY KEY (station_id, observed_at))")
    return cluster, session, session.prepare(
        "INSERT INTO marinewatch.noaa_42001 (station_id, observed_at, payload) VALUES (?, ?, ?)"
    )


def persist_before_commit(session, insert, consumer, message) -> datetime:
    row = message.value
    observed_at = datetime.fromisoformat(row["timestamp"]).replace(tzinfo=timezone.utc)
    session.execute(insert, (row["station_id"], observed_at, json.dumps(row, separators=(",", ":"))))
    # Commit exactly this consumed record, never a later prefetched record.
    tp = TopicPartition(message.topic, message.partition)
    consumer.commit(offsets={tp: OffsetAndMetadata(message.offset + 1, None)})
    return observed_at


def write_status(**values: object) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    prior = {}
    if STATUS.exists():
        try:
            prior = json.loads(STATUS.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    prior.update(values)
    temp = STATUS.with_name(STATUS.name + ".tmp")
    temp.write_text(json.dumps(prior, separators=(",", ":")), encoding="utf-8")
    os.replace(temp, STATUS)


def main() -> None:
    hosts = os.getenv("CASSANDRA_HOSTS", "cassandra").split(",")
    consumer = KafkaConsumer(
        os.getenv("KAFKA_TOPIC", "noaa-42001-observations"),
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        group_id="marinewatch-cassandra-v1", auto_offset_reset="earliest",
        value_deserializer=lambda value: json.loads(value.decode()), enable_auto_commit=False,
        max_poll_records=1,
    )
    cluster = None
    session = None
    insert = None
    processed = 0
    for message in consumer:
        while True:
            try:
                if session is None:
                    cluster, session, insert = connect(hosts)
                observed_at = persist_before_commit(session, insert, consumer, message)
                processed += 1
                write_status(last_committed_at=datetime.now(timezone.utc).isoformat(),
                             last_observed_at=observed_at.isoformat(), processed_count=processed,
                             last_error=None)
                print(f"Persisted and committed station 42001 {observed_at.isoformat()} offset {message.offset}", flush=True)
                break
            except Exception as exc:
                print(f"Cassandra write/offset commit failed; retrying same message without committing: {exc}", flush=True)
                write_status(last_error_at=datetime.now(timezone.utc).isoformat(), last_error=str(exc))
                if cluster is not None:
                    try:
                        cluster.shutdown()
                    except Exception:
                        pass
                cluster = session = insert = None
                time.sleep(5)


if __name__ == "__main__":
    main()

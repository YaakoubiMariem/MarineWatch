"""Persist only marked simulator events in a dedicated Cassandra keyspace/table."""
import json
import os
from datetime import datetime, timezone

from cassandra.cluster import Cluster
from kafka import KafkaConsumer

consumer = KafkaConsumer(
    os.getenv("KAFKA_TOPIC", "noaa-42001-simulated"),
    bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
    group_id="marinewatch-simulation-serving-v1", enable_auto_commit=False,
    auto_offset_reset="earliest", value_deserializer=lambda value: json.loads(value.decode("utf-8")),
)
cluster = Cluster(os.getenv("CASSANDRA_HOSTS", "cassandra").split(","))
session = cluster.connect()
session.execute("CREATE KEYSPACE IF NOT EXISTS marinewatch_simulation WITH replication = {'class':'SimpleStrategy','replication_factor':1}")
session.execute("CREATE TABLE IF NOT EXISTS marinewatch_simulation.noaa_events (event_id text PRIMARY KEY, station_id text, observed_at timestamp, payload text)")
insert = session.prepare("INSERT INTO marinewatch_simulation.noaa_events (event_id, station_id, observed_at, payload) VALUES (?, ?, ?, ?)")
try:
    for message in consumer:
        row = message.value
        if row.get("source_type") != "simulation" or row.get("simulated") is not True:
            raise ValueError("Refusing unmarked or non-simulation payload on simulation topic")
        observed_at = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
        event_id = "sim:{}:{}:{}".format(row["station_id"], row["simulation_run_id"], row["sequence"])
        session.execute(insert, (event_id, row["station_id"], observed_at, json.dumps(row)))
        consumer.commit()
        print("stored simulated event {}".format(event_id), flush=True)
finally:
    consumer.close()
    cluster.shutdown()

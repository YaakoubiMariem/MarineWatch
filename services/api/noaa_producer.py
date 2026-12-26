"""Poll the official NDBC rolling file and publish only confirmed new records."""
import json
import os
import time
from datetime import datetime
from pathlib import Path

import requests
from kafka import KafkaProducer

URL = os.getenv("NOAA_URL", "https://www.ndbc.noaa.gov/data/realtime2/42001.txt")
STATE_DIR = Path(os.getenv("MARINEWATCH_STATE_DIR", "/opt/marinewatch/state"))
STATE = STATE_DIR / "noaa42001_highwater.txt"
STATUS = STATE_DIR / "noaa42001_producer_status.json"
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "300"))
TOPIC = os.getenv("KAFKA_TOPIC", "noaa-42001-observations")


def parse(text: str) -> list[dict[str, str]]:
    header = next((x.lstrip("#").split() for x in text.splitlines() if x.startswith("#YY")), None)
    if not header:
        raise ValueError("NDBC realtime header #YY not found")
    records = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != len(header) or not fields[0].isdigit():
            continue
        row = dict(zip(header, fields))
        try:
            year_text = row["YY"]
            year = int(year_text)
            if len(year_text) <= 2:
                year = 2000 + year if year <= 69 else 1900 + year
            at = datetime(year, int(row["MM"]), int(row["DD"]), int(row["hh"]), int(row["mm"]))
        except (KeyError, ValueError):
            continue
        row["timestamp"] = at.isoformat(timespec="minutes")
        row["station_id"] = "42001"
        records.append(row)
    return records


def write_atomic(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(value, encoding="utf-8")
    os.replace(temp, path)


def write_status(**values: object) -> None:
    previous = {}
    if STATUS.exists():
        try:
            previous = json.loads(STATUS.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    previous.update(values)
    write_atomic(STATUS, json.dumps(previous, separators=(",", ":")))


def publish_new(producer: KafkaProducer, rows: list[dict[str, str]], highwater: datetime | None) -> datetime | None:
    fresh = sorted(
        (r for r in rows if highwater is None or datetime.fromisoformat(r["timestamp"]) > highwater),
        key=lambda r: r["timestamp"],
    )
    if not fresh:
        return highwater
    for row in fresh:
        # Await every broker acknowledgement. A failure leaves highwater unchanged;
        # a retry may publish a duplicate, which downstream keys safely upsert.
        producer.send(TOPIC, key=f"42001|{row['timestamp']}", value=row).get(timeout=30)
    producer.flush(timeout=30)
    return max(datetime.fromisoformat(r["timestamp"]) for r in fresh)


def main() -> None:
    producer = KafkaProducer(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092"),
        value_serializer=lambda value: json.dumps(value, separators=(",", ":")).encode(),
        key_serializer=lambda value: value.encode(), acks="all", retries=10,
        max_in_flight_requests_per_connection=1, request_timeout_ms=30000,
    )
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    highwater = datetime.fromisoformat(STATE.read_text().strip()) if STATE.exists() else None
    while True:
        polled_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        try:
            response = requests.get(URL, timeout=20, headers={"User-Agent": "MarineWatch educational project"})
            response.raise_for_status()
            rows = parse(response.text)
            newest = max((datetime.fromisoformat(r["timestamp"]) for r in rows), default=None)
            if newest is not None and highwater is None:
                highwater = newest
                write_atomic(STATE, highwater.isoformat(timespec="minutes"))
                write_status(last_poll_at=polled_at, last_successful_poll_at=polled_at,
                             highwater=highwater.isoformat(timespec="minutes"), last_delivery_count=0,
                             detail="Watermark seeded; existing rolling observations were not replayed.")
                print(f"Seeded NDBC high-water mark at {highwater}; no historical rows published.", flush=True)
            elif newest is not None:
                next_highwater = publish_new(producer, rows, highwater)
                delivered = max(0, sum(datetime.fromisoformat(r["timestamp"]) > highwater for r in rows))
                if next_highwater != highwater:
                    write_atomic(STATE, next_highwater.isoformat(timespec="minutes"))
                    highwater = next_highwater
                write_status(last_poll_at=polled_at, last_successful_poll_at=polled_at,
                             highwater=(highwater.isoformat(timespec="minutes") if highwater else None),
                             last_delivery_count=delivered, last_delivered_at=(highwater.isoformat(timespec="minutes") if delivered else None),
                             detail=None)
                print(f"Confirmed {delivered} NDBC deliveries through {highwater}.", flush=True)
            else:
                raise ValueError("NDBC response contained no parseable observations")
        except Exception as exc:
            write_status(last_poll_at=polled_at, last_error_at=polled_at, last_error=str(exc))
            print(f"NDBC poll or Kafka delivery failed; high-water mark unchanged: {exc}", flush=True)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()

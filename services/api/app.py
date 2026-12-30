import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from cassandra.cluster import Cluster
from kafka import KafkaAdminClient
from kafka.errors import KafkaError

app = FastAPI(title="MarineWatch API", version="1.0.0")
DATA_ROOT = Path(os.getenv("DATA_ROOT", "/opt/marinewatch/data"))
REPORTS = Path("/opt/marinewatch/reports")
STATE_ROOT = Path(os.getenv("MARINEWATCH_STATE_DIR", "/opt/marinewatch/state"))
BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def cassandra_session():
    cluster = Cluster(os.getenv("CASSANDRA_HOSTS", "cassandra").split(","), connect_timeout=3)
    session = cluster.connect()
    session.execute("CREATE KEYSPACE IF NOT EXISTS marinewatch WITH replication = {'class':'SimpleStrategy','replication_factor':1}")
    return cluster, session


def parse_timestamp(value: Any) -> datetime:
    if isinstance(value, datetime):
        result = value
    else:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return result if result.tzinfo else result.replace(tzinfo=timezone.utc)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "marinewatch-api"}


@app.get("/api/summary")
def summary() -> dict[str, Any]:
    report = load_json(REPORTS / "acquisition_validation.json")
    quality_path = REPORTS / "data_quality_report.md"
    return {
        "scope": {"obis_years": "2000-2004", "noaa_station": "42001", "region": "Gulf of Mexico marine polygon"},
        "acquisition": report,
        "total_raw_bytes": int(report.get("acquired_bytes", 0)),
        "quality_report_available": quality_path.exists(),
        "raw_root": str(DATA_ROOT),
    }


@app.get("/api/noaa/archive")
def noaa_archive() -> dict[str, Any]:
    root = DATA_ROOT / "raw" / "noaa" / "historical"
    files = []
    for path in sorted(root.glob("42001h*.txt.gz")):
        files.append({"file": path.name, "bytes": path.stat().st_size})
    return {"station": "42001", "archives": files, "bytes_total": sum(x["bytes"] for x in files)}


@app.get("/api/kafka/status")
def kafka_status() -> dict[str, Any]:
    try:
        admin = KafkaAdminClient(bootstrap_servers=BOOTSTRAP, request_timeout_ms=2500)
        topics = sorted(admin.list_topics())
        admin.close()
        return {"connected": True, "topics": topics}
    except KafkaError as exc:
        return {"connected": False, "detail": str(exc)}


@app.get("/api/noaa/realtime")
def noaa_realtime() -> dict[str, Any]:
    path = DATA_ROOT / "raw" / "noaa" / "realtime" / "42001.txt"
    if not path.exists():
        return {"available": False}
    return {"available": True, "file": path.name, "bytes": path.stat().st_size,
            "note": "Acquisition snapshot; a rolling NOAA text file, not an unbroken sensor stream."}


@app.get("/api/noaa/live")
def noaa_live() -> dict[str, Any]:
    try:
        cluster = Cluster(os.getenv("CASSANDRA_HOSTS", "cassandra").split(","), connect_timeout=2)
        session = cluster.connect()
        rows = session.execute("SELECT observed_at, payload FROM marinewatch.noaa_42001 WHERE station_id='42001' ORDER BY observed_at DESC LIMIT 100")
        result = [{"observed_at": row.observed_at.isoformat(), "payload": json.loads(row.payload)} for row in rows]
        cluster.shutdown()
        return {"available": True, "source": "Kafka observations persisted in Cassandra", "rows": result}
    except Exception as exc:
        return {"available": False, "detail": str(exc), "rows": []}


@app.get("/api/noaa/simulation")
def noaa_simulation() -> dict[str, Any]:
    cluster = None
    try:
        cluster = Cluster(os.getenv("CASSANDRA_HOSTS", "cassandra").split(","), connect_timeout=2)
        session = cluster.connect()
        rows = session.execute("SELECT event_id, observed_at, payload FROM marinewatch_simulation.noaa_events LIMIT 100")
        result = [{"event_id": row.event_id, "observed_at": row.observed_at.isoformat(),
                   "payload": json.loads(row.payload)} for row in rows]
        return {"available": True, "source_type": "simulation", "rows": result}
    except Exception as exc:
        return {"available": False, "source_type": "simulation", "detail": str(exc), "rows": []}
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.post("/internal/simulation/windows")
def write_simulation_windows(payload: dict[str, Any]) -> dict[str, Any]:
    rows = payload.get("rows", [])
    cluster = None
    try:
        cluster, session = cassandra_session()
        session.execute("CREATE KEYSPACE IF NOT EXISTS marinewatch_simulation WITH replication = {'class':'SimpleStrategy','replication_factor':1}")
        session.execute("CREATE TABLE IF NOT EXISTS marinewatch_simulation.noaa_windows (station_id text, window_start timestamp, window_end timestamp, event_count int, valid_wtmp_count int, mean_wtmp_c double, min_wtmp_c double, max_wtmp_c double, source_type text, PRIMARY KEY ((station_id), window_start))")
        statement = session.prepare("INSERT INTO marinewatch_simulation.noaa_windows (station_id, window_start, window_end, event_count, valid_wtmp_count, mean_wtmp_c, min_wtmp_c, max_wtmp_c, source_type) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)")
        stored = 0
        for row in rows:
            if row.get("source_type") != "simulation":
                raise HTTPException(status_code=400, detail="Simulation windows must be marked source_type=simulation")
            session.execute(statement, (row["station_id"], parse_timestamp(row["window_start"]), parse_timestamp(row["window_end"]),
                int(row["event_count"]), int(row["valid_wtmp_count"]), row.get("mean_wtmp_c"),
                row.get("min_wtmp_c"), row.get("max_wtmp_c"), "simulation"))
            stored += 1
        return {"stored": stored, "source_type": "simulation"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Simulation window serving write failed: {}".format(exc))
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.get("/api/noaa/simulation/windows")
def read_simulation_windows() -> dict[str, Any]:
    cluster = None
    try:
        cluster, session = cassandra_session()
        rows = session.execute("SELECT station_id, window_start, window_end, event_count, valid_wtmp_count, mean_wtmp_c, min_wtmp_c, max_wtmp_c, source_type FROM marinewatch_simulation.noaa_windows WHERE station_id='42001' LIMIT 200")
        return {"available": True, "source_type": "simulation", "rows": [
            {"station_id": r.station_id, "window_start": r.window_start.isoformat(),
             "window_end": r.window_end.isoformat(), "event_count": r.event_count,
             "valid_wtmp_count": r.valid_wtmp_count, "mean_wtmp_c": r.mean_wtmp_c,
             "min_wtmp_c": r.min_wtmp_c, "max_wtmp_c": r.max_wtmp_c, "source_type": r.source_type}
            for r in rows]}
    except Exception as exc:
        return {"available": False, "source_type": "simulation", "detail": str(exc), "rows": []}
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.post("/internal/simulation/alerts")
def write_simulation_alerts(payload: dict[str, Any]) -> dict[str, Any]:
    rows = payload.get("rows", [])
    cluster = None
    try:
        cluster, session = cassandra_session()
        session.execute("CREATE KEYSPACE IF NOT EXISTS marinewatch_simulation WITH replication = {'class':'SimpleStrategy','replication_factor':1}")
        session.execute("CREATE TABLE IF NOT EXISTS marinewatch_simulation.noaa_alerts (event_id text PRIMARY KEY, station_id text, observed_at timestamp, wtmp_c double, alert_type text, source_type text)")
        statement = session.prepare("INSERT INTO marinewatch_simulation.noaa_alerts (event_id, station_id, observed_at, wtmp_c, alert_type, source_type) VALUES (?, ?, ?, ?, ?, ?)")
        stored = 0
        for row in rows:
            if row.get("source_type") != "simulation":
                raise HTTPException(status_code=400, detail="Simulation alerts must be marked source_type=simulation")
            session.execute(statement, (row["event_id"], row["station_id"], parse_timestamp(row["observed_at"]),
                row.get("wtmp_c"), row["alert_type"], "simulation"))
            stored += 1
        return {"stored": stored, "source_type": "simulation"}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Simulation alert serving write failed: {}".format(exc))
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.get("/api/noaa/simulation/alerts")
def read_simulation_alerts() -> dict[str, Any]:
    cluster = None
    try:
        cluster, session = cassandra_session()
        rows = session.execute("SELECT event_id, station_id, observed_at, wtmp_c, alert_type, source_type FROM marinewatch_simulation.noaa_alerts LIMIT 200")
        return {"available": True, "source_type": "simulation", "rows": [
            {"event_id": r.event_id, "station_id": r.station_id, "observed_at": r.observed_at.isoformat(),
             "wtmp_c": r.wtmp_c, "alert_type": r.alert_type, "source_type": r.source_type} for r in rows]}
    except Exception as exc:
        return {"available": False, "source_type": "simulation", "detail": str(exc), "rows": []}
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.get("/api/dashboard/analytics")
def dashboard_analytics() -> dict[str, Any]:
    cluster = None
    try:
        cluster, session = cassandra_session()
        row = session.execute("SELECT payload, updated_at FROM marinewatch.batch_indicators WHERE metric_key='batch:summary'").one()
        if not row:
            return {"available": False, "detail": "No batch summary has been served to Cassandra yet.", "data": {}}
        return {"available": True, "updated_at": row.updated_at.isoformat() if row.updated_at else None,
                "data": json.loads(row.payload)}
    except Exception as exc:
        return {"available": False, "detail": "Cassandra batch serving read failed: {}".format(exc), "data": {}}
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.post("/internal/batch/indicators")
def write_batch_indicators(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload.get("summary")
    if not isinstance(summary, dict) or not summary:
        raise HTTPException(status_code=400, detail="summary must be a non-empty object")
    cluster = None
    try:
        cluster, session = cassandra_session()
        session.execute("CREATE TABLE IF NOT EXISTS marinewatch.batch_indicators (metric_key text PRIMARY KEY, payload text, updated_at timestamp)")
        session.execute("INSERT INTO marinewatch.batch_indicators (metric_key, payload, updated_at) VALUES (%s, %s, %s)",
                        ("batch:summary", json.dumps(summary, default=str), datetime.now(timezone.utc)))
        return {"stored": True, "metric_key": "batch:summary", "generated_at": summary.get("generated_at")}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Cassandra batch serving write failed: {}".format(exc))
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.get("/api/noaa/stream-status")
def stream_status() -> dict[str, Any]:
    producer = load_json(STATE_ROOT / "noaa42001_producer_status.json")
    consumer = load_json(STATE_ROOT / "noaa42001_consumer_status.json")
    kafka = kafka_status()
    live = noaa_live()
    return {"kafka": kafka, "producer": producer, "consumer": consumer,
            "latest_observation": (live.get("rows") or [None])[0],
            "messages_committed": consumer.get("processed_count", 0),
            "available": bool(kafka.get("connected") and live.get("available"))}


@app.post("/internal/noaa/window-metrics")
def write_window_metrics(payload: dict[str, Any]) -> dict[str, Any]:
    rows = payload.get("rows", [])
    cluster = None
    try:
        cluster, session = cassandra_session()
        session.execute("CREATE TABLE IF NOT EXISTS marinewatch.noaa_42001_window_metrics (station_id text, window_start timestamp, window_end timestamp, observation_count int, valid_wtmp_count int, missing_wtmp_count int, mean_wtmp_c double, min_wtmp_c double, max_wtmp_c double, PRIMARY KEY (station_id, window_start))")
        statement = session.prepare("INSERT INTO marinewatch.noaa_42001_window_metrics (station_id, window_start, window_end, observation_count, valid_wtmp_count, missing_wtmp_count, mean_wtmp_c, min_wtmp_c, max_wtmp_c) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)")
        for row in rows:
            if row.get("station_id") != "42001":
                continue
            session.execute(statement, ("42001", parse_timestamp(row["window_start"]), parse_timestamp(row["window_end"]),
                int(row["observation_count"]), int(row["valid_wtmp_count"]), int(row["missing_wtmp_count"]),
                row.get("mean_wtmp_c"), row.get("min_wtmp_c"), row.get("max_wtmp_c")))
        return {"stored": len(rows)}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Cassandra window metric write failed: {}".format(exc))
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.get("/api/noaa/window-metrics")
def read_window_metrics() -> dict[str, Any]:
    cluster = None
    try:
        cluster, session = cassandra_session()
        rows = session.execute("SELECT station_id, window_start, window_end, observation_count, valid_wtmp_count, missing_wtmp_count, mean_wtmp_c, min_wtmp_c, max_wtmp_c FROM marinewatch.noaa_42001_window_metrics WHERE station_id='42001' ORDER BY window_start DESC LIMIT 500")
        result = [{"station_id": row.station_id, "window_start": row.window_start.isoformat(),
                   "window_end": row.window_end.isoformat(), "observation_count": row.observation_count,
                   "valid_wtmp_count": row.valid_wtmp_count, "missing_wtmp_count": row.missing_wtmp_count,
                   "mean_wtmp_c": row.mean_wtmp_c, "min_wtmp_c": row.min_wtmp_c, "max_wtmp_c": row.max_wtmp_c}
                  for row in rows]
        return {"available": True, "rows": sorted(result, key=lambda x: x["window_start"], reverse=True)}
    except Exception as exc:
        return {"available": False, "detail": str(exc), "rows": []}
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.post("/internal/noaa/anomalies")
def write_anomalies(payload: dict[str, Any]) -> dict[str, Any]:
    rows = payload.get("rows", [])
    cluster = None
    try:
        cluster, session = cassandra_session()
        session.execute("CREATE TABLE IF NOT EXISTS marinewatch.noaa_42001_anomalies (station_id text, observation_timestamp timestamp, anomaly_type text, event_id text, temperature double, rolling_mean double, z_score double, detection_timestamp timestamp, PRIMARY KEY (station_id, observation_timestamp, anomaly_type))")
        statement = session.prepare("INSERT INTO marinewatch.noaa_42001_anomalies (station_id, observation_timestamp, anomaly_type, event_id, temperature, rolling_mean, z_score, detection_timestamp) VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
        for row in rows:
            if row.get("station_id") != "42001":
                continue
            session.execute(statement, ("42001", parse_timestamp(row["observation_timestamp"]), row["anomaly_type"],
                row["event_id"], row.get("temperature"), row.get("rolling_mean"), row.get("z_score"),
                parse_timestamp(row["detection_timestamp"])))
        return {"stored": len(rows)}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Cassandra anomaly write failed: {}".format(exc))
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.get("/api/noaa/anomalies")
def read_anomalies() -> dict[str, Any]:
    cluster = None
    try:
        cluster, session = cassandra_session()
        rows = session.execute("SELECT station_id, observation_timestamp, anomaly_type, event_id, temperature, rolling_mean, z_score, detection_timestamp FROM marinewatch.noaa_42001_anomalies WHERE station_id='42001' ORDER BY observation_timestamp DESC LIMIT 500")
        result = [{"station_id": row.station_id, "observation_timestamp": row.observation_timestamp.isoformat(),
                   "anomaly_type": row.anomaly_type, "event_id": row.event_id, "temperature": row.temperature,
                   "rolling_mean": row.rolling_mean, "z_score": row.z_score,
                   "detection_timestamp": row.detection_timestamp.isoformat()} for row in rows]
        return {"available": True, "rows": sorted(result, key=lambda x: x["observation_timestamp"], reverse=True)}
    except Exception as exc:
        return {"available": False, "detail": str(exc), "rows": []}
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.post("/internal/noaa/historical-anomalies")
def write_historical_anomalies(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload.get("summary")
    if not isinstance(summary, dict) or summary.get("source_type") != "historical" or summary.get("period") != "2000-2004" or not isinstance(summary.get("rows"), list) or len(summary["rows"]) > 500:
        raise HTTPException(status_code=400, detail="Invalid historical NOAA summary")
    cluster = None
    try:
        cluster, session = cassandra_session()
        session.execute("CREATE TABLE IF NOT EXISTS marinewatch.batch_indicators (metric_key text PRIMARY KEY, payload text, updated_at timestamp)")
        session.execute("INSERT INTO marinewatch.batch_indicators (metric_key, payload, updated_at) VALUES (%s, %s, %s)",
                        ("noaa:historical-anomalies", json.dumps(summary, default=str, allow_nan=False), datetime.now(timezone.utc)))
        return {"stored": True, "total": summary.get("total")}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Historical anomaly write failed: {}".format(exc))
    finally:
        if cluster is not None:
            cluster.shutdown()


@app.get("/api/noaa/historical-anomalies")
def read_historical_anomalies() -> dict[str, Any]:
    cluster = None
    try:
        cluster, session = cassandra_session()
        row = session.execute("SELECT payload, updated_at FROM marinewatch.batch_indicators WHERE metric_key='noaa:historical-anomalies'").one()
        if row is None:
            return {"available": False, "detail": "Historical NOAA analysis has not been served yet.", "rows": []}
        return {**json.loads(row.payload), "available": True, "updated_at": row.updated_at.isoformat()}
    except Exception as exc:
        return {"available": False, "detail": str(exc), "rows": []}
    finally:
        if cluster is not None:
            cluster.shutdown()

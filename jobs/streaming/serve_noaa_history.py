#!/usr/bin/env python3
"""Serve real NOAA stream history from Iceberg to Cassandra via the API.

Run explicitly with spark-submit. Existing source tables are preserved.
"""
import json
import os
import urllib.request

from pyspark.sql import SparkSession

from anomaly_detection import detect_temperature_anomalies


API_URL = os.getenv("MARINEWATCH_API_URL", "http://api:8000").rstrip("/")
SILVER = "mw.silver.noaa_42001_stream_events"
WINDOWS = "mw.gold.noaa_42001_stream_windows"
ALERTS = "mw.gold.noaa_42001_wtmp_anomalies_v2"


def publish(path, rows):
    request = urllib.request.Request(
        API_URL + path,
        data=json.dumps({"rows": rows}, default=str).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.load(response)
    if result.get("stored") != len(rows):
        raise RuntimeError("Unexpected serving response for " + path)


def publish_frame(path, frame):
    count = 0
    batch = []
    for row in frame.toLocalIterator():
        batch.append(row.asDict(recursive=True))
        if len(batch) == 250:
            publish(path, batch)
            count += len(batch)
            batch = []
    if batch:
        publish(path, batch)
        count += len(batch)
    if count == 0:
        # Create the serving table even when there are no observations to publish.
        publish(path, [])
    return count


def main():
    spark = (SparkSession.builder.appName("MarineWatch NOAA history serving")
        .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
        .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.mw.type", "hive")
        .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
        .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
        .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
        .config("spark.sql.session.timeZone", "UTC")
        .enableHiveSupport().getOrCreate())
    spark.sparkContext.setLogLevel("WARN")
    try:
        if not spark.catalog.tableExists(SILVER):
            raise RuntimeError("Missing real NOAA Silver table: " + SILVER)
        history = spark.table(SILVER).where("station_id = '42001'")
        alerts = detect_temperature_anomalies(
            history, low_c=float(os.getenv("WTMP_LOW_C", "10")),
            high_c=float(os.getenv("WTMP_HIGH_C", "32")),
            z_threshold=float(os.getenv("WTMP_Z_THRESHOLD", "3")),
            rapid_change_c=float(os.getenv("WTMP_RAPID_CHANGE_C", "2"))).cache()
        alert_count = alerts.count()
        if alert_count:
            if not spark.catalog.tableExists(ALERTS):
                alerts.writeTo(ALERTS).using("iceberg").create()
            else:
                alerts.createOrReplaceTempView("noaa_history_alerts")
                spark.sql("MERGE INTO " + ALERTS + " t USING noaa_history_alerts s "
                          "ON t.event_id = s.event_id WHEN MATCHED THEN UPDATE SET * "
                          "WHEN NOT MATCHED THEN INSERT *")
        served_alerts = publish_frame("/internal/noaa/anomalies", alerts)
        alerts.unpersist()
        if spark.catalog.tableExists(WINDOWS):
            windows = spark.table(WINDOWS).where("station_id = '42001'")
            served_windows = publish_frame("/internal/noaa/window-metrics", windows)
        else:
            publish("/internal/noaa/window-metrics", [])
            served_windows = 0
        print("NOAA_HISTORY_SERVED alerts={} windows={}".format(served_alerts, served_windows), flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

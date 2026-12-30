#!/usr/bin/env python3
"""Compute and serve the separate 2000–2004 NOAA archive analysis."""
import json
import os
import urllib.request
import argparse

from pyspark.sql import SparkSession, functions as F

from anomaly_detection import detect_temperature_anomalies


SOURCE = "mw.silver.noaa_42001_hourly_curated"
TARGET = "mw.gold.noaa_42001_historical_wtmp_anomalies"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--serve-only", action="store_true", help="Read Silver and serve the summary without writing Iceberg")
    args = parser.parse_args()
    spark = (SparkSession.builder.appName("MarineWatch NOAA historical anomalies")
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
        history = (spark.table(SOURCE).where("station_id = '42001' AND observed_at >= '2000-01-01' AND observed_at < '2005-01-01'")
                   .select(F.col("observation_id").alias("event_id"), "station_id", "observed_at", "wtmp_c"))
        alerts = detect_temperature_anomalies(history).cache()
        total = alerts.count()
        if total and not args.serve_only:
            if not spark.catalog.tableExists(TARGET):
                alerts.writeTo(TARGET).using("iceberg").create()
            else:
                alerts.createOrReplaceTempView("noaa_archive_alerts")
                spark.sql("MERGE INTO " + TARGET + " t USING noaa_archive_alerts s ON t.event_id = s.event_id "
                          "WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *")
        types = {row["anomaly_type"]: row["count"] for row in alerts.groupBy("anomaly_type").count().collect()}
        max_z = alerts.agg(F.max(F.abs("z_score")).alias("max_z")).first()["max_z"]
        rows = [row.asDict(recursive=True) for row in alerts.orderBy(F.desc("observation_timestamp"), "anomaly_type").limit(500).collect()]
        summary = {"source_type": "historical", "period": "2000-2004", "station_id": "42001",
                   "total": total, "types": types, "max_abs_z": max_z, "rows": rows,
                   "row_limit": 500, "window_observations": 24, "minimum_history": 12,
                   "iceberg_gold_written": bool(total and not args.serve_only)}
        request = urllib.request.Request(
            os.getenv("MARINEWATCH_API_URL", "http://api:8000").rstrip("/") + "/internal/noaa/historical-anomalies",
            data=json.dumps({"summary": summary}, default=str, allow_nan=False).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=60) as response:
            if not json.load(response).get("stored"):
                raise RuntimeError("Historical summary was not stored")
        print("NOAA_HISTORICAL_ALERTS total={} displayed={} types={}".format(total, len(rows), types), flush=True)
        alerts.unpersist()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

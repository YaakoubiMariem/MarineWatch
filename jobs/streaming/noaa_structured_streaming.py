#!/usr/bin/env python3
"""Kafka -> Iceberg Bronze/Silver/Gold + Cassandra serving metrics via MarineWatch API."""
import json
import os
import urllib.request

from pyspark.sql import SparkSession, functions as F, types as T

KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
TOPIC = os.getenv("KAFKA_TOPIC", "noaa-42001-observations")
CHECKPOINT = os.getenv("CHECKPOINT_ROOT", "/opt/marinewatch/state/structured-streaming")
API_URL = os.getenv("MARINEWATCH_API_URL", "http://api:8000")
HIGH_C = float(os.getenv("WTMP_HIGH_C", "32"))
LOW_C = float(os.getenv("WTMP_LOW_C", "10"))
Z_THRESHOLD = float(os.getenv("WTMP_Z_THRESHOLD", "3"))
RAPID_CHANGE_C = float(os.getenv("WTMP_RAPID_CHANGE_C", "2"))

JSON_SCHEMA = T.StructType([T.StructField(name, T.StringType(), True) for name in [
    "timestamp", "station_id", "YY", "MM", "DD", "hh", "mm", "WDIR", "WD", "WSPD", "GST",
    "WVHT", "DPD", "APD", "MWD", "PRES", "BAR", "ATMP", "WTMP", "DEWP", "VIS", "PTDY", "TIDE",
]])
NUMERIC_FIELDS = ["WDIR", "WD", "WSPD", "GST", "WVHT", "DPD", "APD", "MWD", "PRES", "BAR",
                  "ATMP", "WTMP", "DEWP", "VIS", "PTDY", "TIDE"]

spark = (SparkSession.builder.appName("MarineWatch NOAA Structured Streaming")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.hadoop.dfs.replication", "1")
    .config("spark.hadoop.iceberg.engine.hive.enabled", "true")
    .config("spark.sql.session.timeZone", "UTC")
    .config("spark.sql.ansi.enabled", "false")
    .getOrCreate())
spark.sparkContext.setLogLevel(os.getenv("SPARK_LOG_LEVEL", "WARN"))
spark.sql("CREATE NAMESPACE IF NOT EXISTS mw.bronze")


def post_json(path: str, rows, allow_empty: bool = False) -> None:
    if not rows and not allow_empty:
        return
    request = urllib.request.Request(
        API_URL.rstrip("/") + path,
        data=json.dumps({"rows": rows}, default=str).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=20) as response:
        if response.status < 200 or response.status >= 300:
            raise RuntimeError("MarineWatch API returned HTTP {}".format(response.status))


def merge_batch(frame, table: str, keys) -> None:
    if frame.rdd.isEmpty():
        return
    if not spark.catalog.tableExists(table):
        frame.writeTo(table).using("iceberg").create()
        return
    # foreachBatch callbacks may use a thread-local active SparkSession. Register
    # and resolve the view through the DataFrame's session, and keep names
    # isolated by target so concurrent queries cannot overwrite one another.
    source_view = "mw_stream_merge_" + table.replace(".", "_")
    session = frame.sparkSession
    frame.createOrReplaceTempView(source_view)
    condition = " AND ".join("t.{0} = s.{0}".format(key) for key in keys)
    session.sql("MERGE INTO {table} t USING {source_view} s ON {condition} "
                "WHEN NOT MATCHED THEN INSERT *".format(
                    table=table, source_view=source_view, condition=condition))


def bronze_batch(batch, batch_id: int) -> None:
    if batch.rdd.isEmpty():
        return
    # Batch Iceberg catalog creation applies the Hive storage handler property;
    # MERGE on Kafka coordinates makes this foreachBatch retry-safe.
    merge_batch(batch, "mw.bronze.noaa_kafka_raw_stream", ["kafka_topic", "kafka_partition", "kafka_offset"])
    print("batch={} bronze_messages={}".format(batch_id, batch.count()), flush=True)


def parse_kafka(kafka_frame):
    raw = kafka_frame.select(
        F.col("topic").alias("kafka_topic"), F.col("partition").alias("kafka_partition"),
        F.col("offset").alias("kafka_offset"), F.col("timestamp").alias("kafka_timestamp"),
        F.col("key").cast("string").alias("kafka_key"), F.col("value").cast("string").alias("payload_json"),
        F.current_timestamp().alias("ingested_at"),
    )
    parsed = raw.withColumn("p", F.from_json("payload_json", JSON_SCHEMA))
    out = parsed.select("kafka_topic", "kafka_partition", "kafka_offset", "kafka_timestamp", "kafka_key",
                        "payload_json", "ingested_at", F.col("p.station_id").alias("station_id"),
                        F.to_timestamp("p.timestamp").alias("observed_at"), *[F.col("p." + c).alias(c) for c in NUMERIC_FIELDS])
    for field in NUMERIC_FIELDS:
        out = out.withColumn(field.lower(),
            F.when(F.col(field).isNull() | F.upper(F.trim(F.col(field))).isin("", "MM", "999", "999.0", "9999", "9999.0"),
                   F.lit(None).cast("double"))
             .otherwise(F.col(field).cast("double")))
    out = (out.withColumn("station_id", F.coalesce(F.col("station_id"), F.lit("42001")))
           .withColumn("event_id", F.sha2(F.concat_ws("|", "station_id", F.col("observed_at").cast("string")), 256))
           .withColumn("wtmp_c", F.col("wtmp")).drop("WTMP", "WDIR", "WD", "WSPD", "GST", "WVHT", "DPD", "APD", "MWD", "PRES", "BAR", "ATMP", "DEWP", "VIS", "PTDY", "TIDE"))
    return raw, out


def event_batch(batch, batch_id: int) -> None:
    if batch.rdd.isEmpty():
        return
    # A stable station/timestamp event id makes Iceberg MERGE safe if Spark retries a batch.
    events = (batch.where((F.col("station_id") == "42001") & F.col("observed_at").isNotNull())
              .dropDuplicates(["station_id", "observed_at"]))
    if events.rdd.isEmpty():
        return
    merge_batch(events, "mw.silver.noaa_42001_stream_events", ["event_id"])
    from anomaly_detection import detect_temperature_anomalies
    history = spark.table("mw.silver.noaa_42001_stream_events")
    keys = events.select("event_id").distinct()
    # Compute the rolling reference over the full history before selecting new events.
    alerts = detect_temperature_anomalies(history, low_c=LOW_C, high_c=HIGH_C,
                                          z_threshold=Z_THRESHOLD, rapid_change_c=RAPID_CHANGE_C).join(keys, "event_id", "inner")
    merge_batch(alerts, "mw.gold.noaa_42001_wtmp_anomalies_v2", ["event_id"])
    alert_rows = [row.asDict(recursive=True) for row in alerts.collect()]
    post_json("/internal/noaa/anomalies", alert_rows, allow_empty=True)
    print("batch={} silver_events={} alerts={}".format(batch_id, events.count(), len(alert_rows)), flush=True)


def window_batch(batch, batch_id: int) -> None:
    if batch.rdd.isEmpty():
        return
    metrics = batch.select(F.col("station_id"), F.col("window.start").alias("window_start"),
                           F.col("window.end").alias("window_end"), "observation_count", "valid_wtmp_count",
                           "missing_wtmp_count", "mean_wtmp_c", "min_wtmp_c", "max_wtmp_c")
    merge_batch(metrics, "mw.gold.noaa_42001_stream_windows", ["station_id", "window_start"])
    post_json("/internal/noaa/window-metrics", [row.asDict(recursive=True) for row in metrics.collect()])
    print("batch={} closed_windows={}".format(batch_id, metrics.count()), flush=True)


def main() -> None:
    source = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", KAFKA)
              .option("subscribe", TOPIC).option("startingOffsets", "earliest")
              .option("failOnDataLoss", "false").option("maxOffsetsPerTrigger", "500").load())
    bronze_raw, parsed = parse_kafka(source)
    raw_query = (bronze_raw.writeStream.queryName("marinewatch_noaa_bronze")
                 .outputMode("append").option("checkpointLocation", CHECKPOINT + "/bronze_stream")
                 .foreachBatch(bronze_batch).start())

    valid = (parsed.where((F.col("station_id") == "42001") & F.col("observed_at").isNotNull())
             .withWatermark("observed_at", os.getenv("NOAA_EVENT_WATERMARK", "20 minutes"))
             .dropDuplicates(["station_id", "observed_at"]))
    event_query = (valid.writeStream.queryName("marinewatch_noaa_silver_and_alerts")
                   .outputMode("append").option("checkpointLocation", CHECKPOINT + "/events")
                   .foreachBatch(event_batch).start())

    windowed = (parsed.where((F.col("station_id") == "42001") & F.col("observed_at").isNotNull())
                .withWatermark("observed_at", os.getenv("NOAA_EVENT_WATERMARK", "20 minutes"))
                .groupBy(F.window("observed_at", os.getenv("NOAA_WINDOW", "15 minutes")), "station_id")
                .agg(F.count(F.lit(1)).alias("observation_count"), F.count("wtmp_c").alias("valid_wtmp_count"),
                     (F.count(F.lit(1)) - F.count("wtmp_c")).alias("missing_wtmp_count"),
                     F.avg("wtmp_c").alias("mean_wtmp_c"), F.min("wtmp_c").alias("min_wtmp_c"),
                     F.max("wtmp_c").alias("max_wtmp_c")))
    window_query = (windowed.writeStream.queryName("marinewatch_noaa_window_metrics")
                    .outputMode("append").option("checkpointLocation", CHECKPOINT + "/windows")
                    .foreachBatch(window_batch).start())
    print("Started NOAA Structured Streaming queries: {}, {}, {}".format(
        raw_query.id, event_query.id, window_query.id), flush=True)
    spark.streams.awaitAnyTermination()


if __name__ == "__main__":
    main()

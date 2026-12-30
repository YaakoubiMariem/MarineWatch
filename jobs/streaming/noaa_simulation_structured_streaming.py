"""Kafka simulation topic -> isolated Iceberg and Cassandra outputs."""
import json
import os
import urllib.request

from pyspark.sql import SparkSession, functions as F, types as T

KAFKA = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
TOPIC = os.getenv("KAFKA_TOPIC", "noaa-42001-simulated")
CHECKPOINT = os.getenv("CHECKPOINT_ROOT", "hdfs://namenode:9000/warehouse/marinewatch-simulation/checkpoints")
API_URL = os.getenv("MARINEWATCH_API_URL", "http://api:8000")
schema = T.StructType([
    T.StructField("source_type", T.StringType()),
    T.StructField("simulation_run_id", T.StringType()),
    T.StructField("simulated", T.BooleanType()),
    T.StructField("station_id", T.StringType()),
    T.StructField("timestamp", T.StringType()),
    T.StructField("WTMP", T.StringType()),
    T.StructField("WSPD", T.StringType()),
    T.StructField("sequence", T.LongType()),
])

spark = (SparkSession.builder.appName("MarineWatch simulated NOAA Structured Streaming")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.hadoop.iceberg.engine.hive.enabled", "true")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate())
spark.sparkContext.setLogLevel(os.getenv("SPARK_LOG_LEVEL", "WARN"))
spark.sql("CREATE NAMESPACE IF NOT EXISTS mw.simulation")


def merge(frame, table, keys):
    if frame.rdd.isEmpty():
        return
    if not spark.catalog.tableExists(table):
        frame.writeTo(table).using("iceberg").create()
        return
    view = "sim_merge_" + table.replace(".", "_")
    frame.createOrReplaceTempView(view)
    condition = " AND ".join("t.{0}=s.{0}".format(k) for k in keys)
    columns = frame.columns
    updates = ", ".join("{0}=s.{0}".format(c) for c in columns if c not in keys)
    inserts = ", ".join(columns)
    values = ", ".join("s." + c for c in columns)
    # foreachBatch has its own session: the temp view only exists there.
    frame.sparkSession.sql("MERGE INTO {t} t USING {v} s ON {c} WHEN MATCHED THEN UPDATE SET {u} "
              "WHEN NOT MATCHED THEN INSERT ({i}) VALUES ({vals})".format(
                  t=table, v=view, c=condition, u=updates, i=inserts, vals=values))


def post(path, rows):
    values = [r.asDict(recursive=True) for r in rows]
    if not values:
        return
    request = urllib.request.Request(API_URL + path,
        data=json.dumps({"rows": values}, default=str).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status < 200 or response.status >= 300:
            raise RuntimeError("Simulation serving API returned HTTP {}".format(response.status))


def bronze_batch(batch, batch_id):
    merge(batch, "mw.simulation.bronze_noaa_raw", ["kafka_topic", "kafka_partition", "kafka_offset"])


def event_batch(batch, batch_id):
    events = batch.dropDuplicates(["event_id"])
    merge(events, "mw.simulation.silver_noaa_events", ["event_id"])


def window_batch(batch, batch_id):
    merge(batch, "mw.simulation.gold_noaa_windows", ["station_id", "window_start"])
    post("/internal/simulation/windows", batch.collect())


def alert_batch(batch, batch_id):
    merge(batch, "mw.simulation.gold_noaa_alerts", ["event_id"])
    post("/internal/simulation/alerts", batch.collect())


source = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", KAFKA)
          .option("subscribe", TOPIC).option("startingOffsets", "earliest").load())
raw = source.select(F.col("topic").alias("kafka_topic"), F.col("partition").alias("kafka_partition"),
    F.col("offset").alias("kafka_offset"), F.col("timestamp").alias("kafka_timestamp"),
    F.col("value").cast("string").alias("payload_json"), F.current_timestamp().alias("ingested_at"))
raw_query = raw.writeStream.outputMode("append").option("checkpointLocation", CHECKPOINT + "/bronze") \
    .foreachBatch(bronze_batch).start()

parsed = (raw.withColumn("p", F.from_json("payload_json", schema))
    .select("kafka_topic", "kafka_partition", "kafka_offset", "kafka_timestamp", "payload_json", "ingested_at",
            F.col("p.source_type").alias("source_type"), F.col("p.simulated").alias("simulated"),
            F.col("p.simulation_run_id").alias("simulation_run_id"),
            F.col("p.station_id").alias("station_id"), F.to_timestamp(F.col("p.timestamp")).alias("observed_at"),
            F.col("p.WTMP").cast("double").alias("wtmp_c"), F.col("p.sequence").alias("sequence"))
    .where((F.col("source_type") == "simulation") & (F.col("simulated") == F.lit(True))
           & F.col("observed_at").isNotNull())
    .withColumn("event_id", F.concat(F.lit("sim:"), F.col("station_id"), F.lit(":"),
        F.col("simulation_run_id"), F.lit(":"), F.col("sequence").cast("string")))
    .withWatermark("observed_at", "30 seconds").dropDuplicates(["event_id"]))
event_query = parsed.writeStream.outputMode("append").option("checkpointLocation", CHECKPOINT + "/silver") \
    .foreachBatch(event_batch).start()

windowed = (parsed.groupBy(F.window("observed_at", "30 seconds"), "station_id")
    .agg(F.count("*").alias("event_count"), F.count("wtmp_c").alias("valid_wtmp_count"),
         F.avg("wtmp_c").alias("mean_wtmp_c"), F.min("wtmp_c").alias("min_wtmp_c"), F.max("wtmp_c").alias("max_wtmp_c"))
    .select(F.lit("simulation").alias("source_type"), "station_id",
        F.col("window.start").alias("window_start"), F.col("window.end").alias("window_end"),
        "event_count", "valid_wtmp_count", "mean_wtmp_c", "min_wtmp_c", "max_wtmp_c"))
window_query = windowed.writeStream.outputMode("append").option("checkpointLocation", CHECKPOINT + "/windows") \
    .foreachBatch(window_batch).start()

alerts = (parsed.where((F.col("wtmp_c") > 32.0) | (F.col("wtmp_c") < 10.0))
    .select(F.col("event_id"), F.lit("simulation").alias("source_type"), "station_id", "observed_at",
            "wtmp_c", F.when(F.col("wtmp_c") > 32.0, "simulated_high_wtmp").otherwise("simulated_low_wtmp").alias("alert_type")))
alert_query = alerts.writeStream.outputMode("append").option("checkpointLocation", CHECKPOINT + "/alerts") \
    .foreachBatch(alert_batch).start()
print("Started four isolated simulation queries on topic {}".format(TOPIC), flush=True)
spark.streams.awaitAnyTermination()

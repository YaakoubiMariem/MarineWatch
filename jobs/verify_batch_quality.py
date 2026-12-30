"""Read-only cold-start assertions for additive curated tables."""
from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.appName("MarineWatch cold-start batch assertions")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.hadoop.iceberg.engine.hive.enabled", "true")
    .enableHiveSupport().getOrCreate())
checks = {
    "mw.bronze.obis_raw_pages": ("content_sha256", 54),
    "mw.bronze.noaa_raw_archives": ("content_sha256", 5),
    "mw.silver.obis_occurrences_curated": ("obs_id", None),
    "mw.silver.noaa_42001_hourly_curated": ("observation_id", None),
}
for table, (key, expected_minimum) in checks.items():
    frame = spark.table(table)
    total = frame.count()
    unique = frame.select(key).distinct().count()
    if total == 0 or total != unique:
        raise SystemExit("FAIL {} rows={} distinct_{}={}".format(table, total, key, unique))
    if expected_minimum is not None and total != expected_minimum:
        raise SystemExit("FAIL {} expected={} actual={}".format(table, expected_minimum, total))
    print("PASS {} rows={} distinct_{}={}".format(table, total, key, unique))
reasons = spark.table("mw.silver.obis_rejected_rows").groupBy("rejection_reason").count().orderBy("rejection_reason")
for row in reasons.collect():
    print("OBIS rejected reason={} count={}".format(row.rejection_reason, row["count"]))
print("NOAA rejected rows={}".format(spark.table("mw.silver.noaa_rejected_rows").count()))
simulation_table = "mw.simulation.silver_noaa_events"
if spark.catalog.tableExists(simulation_table):
    simulated = spark.table(simulation_table)
    total = simulated.count()
    unique = simulated.select("event_id").distinct().count()
    unmarked = simulated.where((F.col("source_type") != "simulation") | (F.col("simulated") != True)).count()
    if total != unique or unmarked != 0:
        raise SystemExit("FAIL simulated stream rows={} unique={} unmarked={}".format(total, unique, unmarked))
    print("PASS isolated simulated Silver rows={} unique_events={} unmarked={}".format(total, unique, unmarked))
spark.stop()

"""Read-only check of Iceberg snapshots and historical snapshot data."""
from pyspark.sql import SparkSession

table = "mw.silver.obis_occurrences_curated"
spark = (SparkSession.builder.appName("MarineWatch Iceberg snapshot verification")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.hadoop.iceberg.engine.hive.enabled", "true")
    .enableHiveSupport().getOrCreate())
if not spark.catalog.tableExists(table):
    raise SystemExit("Curated Iceberg table not found; run the validated cold-start batch first.")
snapshots = spark.sql("SELECT snapshot_id, committed_at FROM {}.snapshots ORDER BY committed_at DESC LIMIT 2".format(table))
rows = snapshots.collect()
if not rows:
    raise SystemExit("Iceberg table has no snapshots to verify.")
for row in rows:
    historical = (spark.read.format("iceberg").option("snapshot-id", str(row.snapshot_id)).load(table))
    print("snapshot_id={} committed_at={} rows={}".format(row.snapshot_id, row.committed_at, historical.count()))
print("Read-only snapshot/time-travel check passed; no table was modified.")
spark.stop()

"""Register the Hive Iceberg handler on new streaming tables without changing files."""
from pyspark.sql import SparkSession

TABLES = [
    "mw.bronze.noaa_kafka_raw",
    "mw.silver.noaa_42001_stream_events",
    "mw.gold.noaa_42001_stream_windows",
    "mw.gold.noaa_42001_wtmp_anomalies",
]
spark = (SparkSession.builder.appName("MarineWatch register streaming Iceberg tables with Hive")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.hadoop.iceberg.engine.hive.enabled", "true")
    .enableHiveSupport().getOrCreate())
spark.sparkContext.setLogLevel("WARN")
for table in TABLES:
    if spark.catalog.tableExists(table):
        spark.sql("ALTER TABLE {} SET TBLPROPERTIES ('storage_handler'='org.apache.iceberg.mr.hive.HiveIcebergStorageHandler')".format(table))
        print("Registered Hive Iceberg storage handler: {}".format(table), flush=True)
    else:
        print("Not created yet; skip: {}".format(table), flush=True)
spark.stop()

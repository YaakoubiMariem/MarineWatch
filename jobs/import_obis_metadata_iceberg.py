"""Load Sqoop-imported HDFS OBIS metadata into an additive Iceberg Bronze table."""
import os
from pyspark.sql import SparkSession, functions as F

source = os.environ.get("SQOOP_HDFS_PATH", "/marinewatch-coldstart/sqoop/obis_dataset_metadata")
spark = (SparkSession.builder.appName("MarineWatch Sqoop OBIS metadata to Iceberg")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.hadoop.iceberg.engine.hive.enabled", "true")
    .getOrCreate())
raw = spark.read.text(source)
parts = F.split(F.col("value"), "\\u0001", -1)
metadata = raw.select(*[parts.getItem(i).alias(name) for i, name in enumerate(
    ["dataset_id", "title", "rights", "citation", "has_rights", "has_citation"])])
metadata = (metadata.where(F.col("dataset_id").isNotNull() & (F.col("dataset_id") != ""))
    .withColumn("has_rights", F.lower(F.col("has_rights")).cast("boolean"))
    .withColumn("has_citation", F.lower(F.col("has_citation")).cast("boolean")))
spark.sql("CREATE NAMESPACE IF NOT EXISTS mw.bronze")
table = "mw.bronze.obis_dataset_metadata"
if not spark.catalog.tableExists(table):
    metadata.writeTo(table).using("iceberg").create()
else:
    metadata.createOrReplaceTempView("sqoop_obis_metadata_source")
    spark.sql("MERGE INTO {} t USING sqoop_obis_metadata_source s ON t.dataset_id=s.dataset_id "
              "WHEN MATCHED THEN UPDATE SET title=s.title, rights=s.rights, citation=s.citation, "
              "has_rights=s.has_rights, has_citation=s.has_citation "
              "WHEN NOT MATCHED THEN INSERT *".format(table))
print("Sqoop metadata imported to Iceberg Bronze; rows={}".format(metadata.count()))
spark.stop()

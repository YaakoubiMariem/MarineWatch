#!/usr/bin/env python3
"""Read existing Iceberg batch tables and export small, real dashboard aggregates.

This job only reads the validated batch tables; it does not replace or rewrite them.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from pyspark.sql import SparkSession, functions as F

ROOT = Path(os.getenv("MARINEWATCH_REPORTS_ROOT", "/opt/marinewatch/reports"))
OUTPUT = ROOT / "dashboard" / "batch_metrics.json"

spark = (SparkSession.builder.appName("MarineWatch dashboard read-only export")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.sql.session.timeZone", "UTC")
    .enableHiveSupport().getOrCreate())
spark.sparkContext.setLogLevel("WARN")

obis = spark.table("mw.silver.obis_occurrences")
species_by_year = (obis.groupBy(F.col("date_year").cast("int").alias("year"))
    .agg(F.count(F.lit(1)).alias("observations"), F.countDistinct("scientificName").alias("species"))
    .orderBy("year"))
top = (obis.groupBy("scientificName").count().orderBy(F.desc("count"), "scientificName").limit(15))
grid = (obis.where(F.col("decimalLatitude").isNotNull() & F.col("decimalLongitude").isNotNull())
    .groupBy((F.floor("decimalLatitude") + F.lit(0.5)).alias("lat"),
             (F.floor("decimalLongitude") + F.lit(0.5)).alias("lon"))
    .agg(F.count(F.lit(1)).alias("observations")).orderBy(F.desc("observations")))
noaa = spark.table("mw.silver.noaa_42001_hourly")
temperature = noaa.agg(F.count(F.lit(1)).alias("rows"), F.count("WTMP").alias("wtmp_present"),
    F.min(F.col("WTMP").cast("double")).alias("minimum_c"), F.max(F.col("WTMP").cast("double")).alias("maximum_c"),
    F.avg(F.col("WTMP").cast("double")).alias("mean_c")).first().asDict()
daily = (noaa.withColumn("observed_at", F.to_timestamp(F.concat_ws(" ", "YYYY", F.lpad("MM", 2, "0"),
             F.lpad("DD", 2, "0"), F.lpad("hh", 2, "0")), "yyyy MM dd HH"))
    .groupBy(F.to_date("observed_at").alias("date"))
    .agg(F.avg(F.col("WTMP").cast("double")).alias("mean_wtmp_c"), F.min(F.col("WTMP").cast("double")).alias("min_wtmp_c"),
         F.max(F.col("WTMP").cast("double")).alias("max_wtmp_c"), F.count("WTMP").alias("valid_rows"))
    .orderBy("date"))

result = {
    "built_at_utc": datetime.now(timezone.utc).isoformat(),
    "source_tables": ["mw.silver.obis_occurrences", "mw.silver.noaa_42001_hourly"],
    "obis": {
        "observations": obis.count(), "distinct_species": obis.select("scientificName").distinct().count(),
        "by_year": [r.asDict(recursive=True) for r in species_by_year.collect()],
        "top_species": [{"scientificName": r[0], "observations": r[1]} for r in top.collect()],
        "spatial_grid": [r.asDict(recursive=True) for r in grid.collect()],
        "spatial_cell_degrees": 1,
    },
    "noaa": {"station_id": "42001", "historical_rows": int(temperature["rows"]),
        "wtmp_present": int(temperature["wtmp_present"]), "minimum_c": temperature["minimum_c"],
        "maximum_c": temperature["maximum_c"], "mean_c": temperature["mean_c"],
        "daily": [r.asDict(recursive=True) for r in daily.collect()]},
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
temporary = OUTPUT.with_suffix(".json.tmp")
temporary.write_text(json.dumps(result, default=str, separators=(",", ":")), encoding="utf-8")
os.replace(temporary, OUTPUT)
print("Dashboard export written from existing Iceberg tables: {} ({} OBIS rows)".format(OUTPUT, result["obis"]["observations"]))
spark.stop()

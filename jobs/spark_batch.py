#!/usr/bin/env python3
"""Additive OBIS/NDBC batch pipeline: raw Iceberg Bronze, quality Silver, Gold, Cassandra serving.

This job intentionally writes only new ``*_curated`` tables. It does not replace
the historical MarineWatch tables. First execution against a real metastore must
be reviewed on the cold-start project before running against persistent data.
"""
import json
import gzip
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from pyspark.sql import SparkSession, Window, functions as F, types as T

ROOT = Path("/opt/marinewatch")
DATA = ROOT / "data/raw"
META = DATA / "obis/dataset_metadata.json"
API_URL = "http://api:8000"

spark = (SparkSession.builder.appName("MarineWatch additive Bronze-Silver-Gold batch")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.mw", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.mw.type", "hive")
    .config("spark.sql.catalog.mw.uri", "thrift://hive-metastore:9083")
    .config("spark.sql.catalog.mw.warehouse", "hdfs://namenode:9000/warehouse")
    .config("spark.hadoop.fs.defaultFS", "hdfs://namenode:9000")
    .config("spark.hadoop.dfs.replication", "1")
    .config("spark.hadoop.iceberg.engine.hive.enabled", "true")
    .config("spark.sql.files.maxPartitionBytes", str(16 * 1024 * 1024))
    .config("spark.sql.shuffle.partitions", "64")
    .config("spark.sql.adaptive.enabled", "true")
    .config("spark.sql.session.timeZone", "UTC")
    .config("spark.sql.ansi.enabled", "false")
    .enableHiveSupport().getOrCreate())
spark.sparkContext.setLogLevel("WARN")
for namespace in ("mw.bronze", "mw.silver", "mw.gold"):
    spark.sql("CREATE NAMESPACE IF NOT EXISTS " + namespace)


def merge_idempotent(frame, table, keys):
    """Create a new table or idempotently upsert rows; never replace a table."""
    frame = frame.dropDuplicates(keys)  # MERGE fails when two source rows share a key
    if frame.rdd.isEmpty():
        print("No rows for " + table)
        return
    if not spark.catalog.tableExists(table):
        frame.writeTo(table).using("iceberg").create()
        return
    view = "batch_merge_" + table.replace(".", "_")
    frame.createOrReplaceTempView(view)
    condition = " AND ".join("t.{0}=s.{0}".format(k) for k in keys)
    cols = frame.columns
    updates = ", ".join("{0}=s.{0}".format(c) for c in cols if c not in keys)
    insert_cols = ", ".join(cols)
    insert_vals = ", ".join("s." + c for c in cols)
    matched = " WHEN MATCHED THEN UPDATE SET " + updates if updates else ""
    spark.sql("MERGE INTO {t} t USING {v} s ON {cond}{matched} "
              "WHEN NOT MATCHED THEN INSERT ({cols}) VALUES ({vals})".format(
                  t=table, v=view, cond=condition, matched=matched,
                  cols=insert_cols, vals=insert_vals))


def count_rows(frame):
    return int(frame.count())


def save_raw_file_bronze(folder, pattern, table, id_column):
    paths = [p.resolve().as_uri() for p in sorted(folder.glob(pattern))]
    if not paths:
        raise FileNotFoundError("No source files matched " + str(folder / pattern))
    raw_files = (spark.read.format("binaryFile").load(paths)
        .select(F.col("path").alias("source_path"), F.col("length").cast("long").alias("source_bytes"),
                F.col("content").alias("raw_content"), F.sha2("content", 256).alias(id_column),
                F.current_timestamp().alias("ingested_at")))
    if spark.catalog.tableExists(table):
        # Raw files never change: append only unseen files instead of rewriting large binaries.
        known = spark.table(table).select(id_column)
        raw_files.join(known, id_column, "left_anti").select(*raw_files.columns).writeTo(table).append()
    else:
        raw_files.writeTo(table).using("iceberg").create()
    return len(paths)


# BRONZE: exact source file bytes are retained in Iceberg before row parsing or filtering.
obis_page_count = save_raw_file_bronze(DATA / "obis/api_pages", "page_*.json",
                                       "mw.bronze.obis_raw_pages", "content_sha256")
noaa_archive_count = save_raw_file_bronze(DATA / "noaa/historical", "42001h*.txt.gz",
                                          "mw.bronze.noaa_raw_archives", "content_sha256")

# SILVER OBIS: parse without changing the Bronze files, validate scope/coordinates/year/rights,
# and preserve every rejected record with a deterministic reason.
metadata = json.loads(META.read_text(encoding="utf-8"))
query = json.loads((DATA / "obis/query.json").read_text(encoding="utf-8"))
geometry = parse_qs(urlparse(query["baseRequestUrl"]).query).get("geometry", [""])[0]
prefix, suffix = "POLYGON((", "))"
if not geometry.startswith(prefix) or not geometry.endswith(suffix):
    raise ValueError("query.json does not contain the expected OBIS polygon WKT")
coordinate_text = geometry[len(prefix):-len(suffix)]
gulf_ring = [(float(pair.split()[0]), float(pair.split()[1])) for pair in coordinate_text.split(",")]


@F.udf(T.BooleanType())
def inside_gulf(longitude, latitude):
    """Ray-cast test against the exact, simplified maritime ring in query.json."""
    if longitude is None or latitude is None:
        return False
    x, y = float(longitude), float(latitude)
    inside = False
    j = len(gulf_ring) - 1
    for i, (xi, yi) in enumerate(gulf_ring):
        xj, yj = gulf_ring[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-15) + xi):
            inside = not inside
        j = i
    return inside


blocked = [str(d["id"]) for d in metadata if not d.get("intellectualrights") or not d.get("citation")]
schema_file = sorted((DATA / "obis/api_pages").glob("page_*.json"))[0].resolve().as_uri()
page_schema = spark.read.option("multiLine", True).json(schema_file).schema
bronze_pages = spark.table("mw.bronze.obis_raw_pages").withColumn(
    "page", F.from_json(F.col("raw_content").cast("string"), page_schema))
records = bronze_pages.select("source_path", "content_sha256", "ingested_at",
                              F.explode("page.results").alias("record"))
obis = records.withColumn("raw_record_json", F.to_json("record")).select("source_path", "ingested_at", "raw_record_json", "record.*")
obis = (obis.withColumn("uuid", F.col("id").cast("string"))
        .withColumn("obs_id", F.coalesce(F.col("uuid"), F.sha2("raw_record_json", 256)))
        .withColumn("obs_year", F.col("date_year").cast("int"))
        .withColumn("latitude", F.col("decimalLatitude").cast("double"))
        .withColumn("longitude", F.col("decimalLongitude").cast("double"))
        .withColumn("inside_gulf_polygon", inside_gulf("longitude", "latitude")))
reason = (F.when(F.col("dataset_id").cast("string").isin(blocked), "missing_rights_or_citation")
          .when(F.col("obs_id").isNull() | (F.trim("obs_id") == ""), "missing_observation_id")
          .when(F.col("obs_year").isNull() | ~F.col("obs_year").between(2000, 2004), "invalid_or_out_of_scope_year")
          .when(F.col("latitude").isNull() | ~F.col("latitude").between(-90, 90) |
                F.col("longitude").isNull() | ~F.col("longitude").between(-180, 180), "invalid_coordinates")
          .when(~F.col("inside_gulf_polygon"), "outside_marine_gulf_polygon"))
obis = obis.withColumn("rejection_reason", reason)
dedup_window = Window.partitionBy("obs_id").orderBy(F.col("ingested_at").desc(), "source_path")
obis = obis.withColumn("duplicate_rank", F.row_number().over(dedup_window))
obis_rejected = (obis.where(F.col("rejection_reason").isNotNull() | (F.col("duplicate_rank") > 1))
                 .withColumn("rejection_reason", F.coalesce("rejection_reason", F.lit("duplicate_uuid")))
                 .withColumn("rejection_id", F.sha2(F.concat_ws("|", "obs_id", "rejection_reason", "source_path"), 256)))
valid_obis = (obis.where(F.col("rejection_reason").isNull() & (F.col("duplicate_rank") == 1))
              .select("obs_id", "source_path", "uuid", "dataset_id", "scientificName", "obs_year",
                      "latitude", "longitude", "eventDate", "raw_record_json"))
# Keep only the audit columns: the full record stays in raw_record_json and in Bronze.
obis_rejected = obis_rejected.select("rejection_id", "rejection_reason", "obs_id", "source_path", "dataset_id",
                                     "scientificName", "obs_year", "latitude", "longitude", "raw_record_json")
merge_idempotent(obis_rejected, "mw.silver.obis_rejected_rows", ["rejection_id"])
merge_idempotent(valid_obis, "mw.silver.obis_occurrences_curated", ["obs_id"])

# SILVER NOAA: retain the unfiltered gzip source in Bronze; parse fields to types and retain
# malformed timestamp rows with a reason. Missing WTMP is a quality count, not row deletion.
if not sorted((DATA / "noaa/historical").glob("42001h*.txt.gz")):
    raise FileNotFoundError("NOAA 42001 historical gzip archives are missing")
fields = "YYYY MM DD hh WD WSPD GST WVHT DPD APD MWD BAR ATMP WTMP DEWP VIS TIDE".split()


@F.udf(T.ArrayType(T.StringType()))
def gunzip_lines(content):
    if content is None:
        return []
    return gzip.decompress(bytes(content)).decode("utf-8", errors="replace").splitlines()


lines = (spark.table("mw.bronze.noaa_raw_archives")
    .select("source_path", "content_sha256", "ingested_at",
            F.explode(gunzip_lines("raw_content")).alias("value"))
    .where(F.col("value").isNotNull() & (F.length(F.trim("value")) > 0) & ~F.col("value").rlike(r"^\s*#")))
parts = F.split(F.trim(F.col("value")), r"\s+")
noaa = lines.select("source_path", "content_sha256", "ingested_at", F.col("value").alias("raw_line"),
                    *[parts.getItem(i).alias(c) for i, c in enumerate(fields)])
for col in fields:
    noaa = noaa.withColumn(col, F.when(F.upper(F.trim(F.col(col))).isin("MM", "999", "999.0", "9999", "9999.0"),
                                      F.lit(None)).otherwise(F.col(col)))
noaa = (noaa.withColumn("station_id", F.lit("42001"))
        .withColumn("observed_at", F.to_timestamp(F.concat_ws(" ", "YYYY", "MM", "DD", "hh"), "yyyy M d H"))
        .withColumn("wtmp_c", F.col("WTMP").cast("double")))
noaa_rejected = (noaa.where(F.col("observed_at").isNull())
    .withColumn("rejection_reason", F.when(~F.col("raw_line").rlike(r"^\s*\d{4}\s+\d{1,2}\s+\d{1,2}"),
                                          "malformed_noaa_record").otherwise("invalid_or_missing_timestamp"))
    .withColumn("rejection_id", F.sha2("raw_line", 256)))
noaa_valid = (noaa.where(F.col("observed_at").isNotNull())
    .withColumn("observation_id", F.sha2(F.concat_ws("|", "station_id", F.col("observed_at").cast("string")), 256))
    .withColumn("duplicate_rank", F.row_number().over(Window.partitionBy("station_id", "observed_at")
        .orderBy(F.col("ingested_at").desc(), "content_sha256", "raw_line"))))
noaa_duplicates = (noaa_valid.where(F.col("duplicate_rank") > 1)
    .withColumn("rejection_reason", F.lit("duplicate_station_timestamp"))
    .withColumn("rejection_id", F.sha2(F.concat_ws("|", "observation_id", "raw_line"), 256)))
noaa_rejected = noaa_rejected.unionByName(noaa_duplicates, allowMissingColumns=True)
noaa_silver = (noaa_valid.where(F.col("duplicate_rank") == 1)
    .select("observation_id", "station_id", "observed_at", *fields, "wtmp_c", "raw_line"))
merge_idempotent(noaa_rejected, "mw.silver.noaa_rejected_rows", ["rejection_id"])
merge_idempotent(noaa_silver, "mw.silver.noaa_42001_hourly_curated", ["observation_id"])

# GOLD: business indicators and explicit quality counts.
obis_silver = spark.table("mw.silver.obis_occurrences_curated")
noaa_silver = spark.table("mw.silver.noaa_42001_hourly_curated")
obis_gold = (obis_silver.withColumn("scientificName", F.coalesce(F.col("scientificName"), F.lit("unknown")))
    .groupBy("obs_year", "scientificName")
    .agg(F.count("*").alias("occurrence_count"), F.countDistinct("dataset_id").alias("dataset_count")))
merge_idempotent(obis_gold, "mw.gold.obis_species_year_curated", ["obs_year", "scientificName"])
noaa_gold = (noaa_silver.withColumn("year", F.year("observed_at"))
    .groupBy("year").agg(F.count("*").alias("measurements"), F.avg("wtmp_c").alias("mean_wtmp_c"),
        F.min("wtmp_c").alias("min_wtmp_c"), F.max("wtmp_c").alias("max_wtmp_c"),
        F.sum(F.when(F.col("wtmp_c").isNull(), 1).otherwise(0)).alias("missing_wtmp_count"))
    .withColumn("metric_id", F.col("year").cast("string")))
merge_idempotent(noaa_gold, "mw.gold.noaa_42001_yearly_curated", ["metric_id"])

quality_frames = []
for source, frame in (("obis", obis_rejected), ("noaa", noaa_rejected)):
    quality_frames.append(frame.groupBy("rejection_reason").count()
        .withColumn("source", F.lit(source)).withColumnRenamed("count", "rejected_count"))
quality = quality_frames[0].unionByName(quality_frames[1])
quality = quality.withColumn("quality_id", F.concat_ws("|", "source", "rejection_reason"))
merge_idempotent(quality, "mw.gold.batch_quality_metrics", ["quality_id"])

# Optional Sqoop-imported dataset metadata contributes a separate Gold quality indicator.
metadata_quality = None
if spark.catalog.tableExists("mw.bronze.obis_dataset_metadata"):
    metadata_quality = (spark.table("mw.bronze.obis_dataset_metadata")
        .groupBy("has_rights", "has_citation").count()
        .withColumn("indicator_id", F.concat_ws("|", F.col("has_rights"), F.col("has_citation"))))
    merge_idempotent(metadata_quality, "mw.gold.obis_metadata_quality_curated", ["indicator_id"])

obis_by_year = [r.asDict(recursive=True) for r in obis_silver.groupBy("obs_year").agg(
    F.count("*").alias("observations"), F.countDistinct("scientificName").alias("species")).orderBy("obs_year").collect()]
top_species = [r.asDict(recursive=True) for r in obis_silver.groupBy("scientificName").count()
    .orderBy(F.desc("count")).limit(20).collect()]
spatial = [r.asDict(recursive=True) for r in obis_silver.groupBy(
    F.floor("latitude").alias("lat"), F.floor("longitude").alias("lon")).count()
    .orderBy(F.desc("count")).limit(200).collect()]
noaa_daily = [r.asDict(recursive=True) for r in noaa_silver.groupBy(F.to_date("observed_at").alias("date"))
    .agg(F.avg("wtmp_c").alias("mean_wtmp_c")).orderBy("date").collect()]
summary = {
    "generated_at": str(spark.sql("SELECT current_timestamp() AS t").first()["t"]),
    "source": "Iceberg curated batch tables; source files retained in Bronze",
    "obis": {"observations": count_rows(obis_silver), "distinct_species": obis_silver.select("scientificName").distinct().count(),
             "by_year": obis_by_year, "top_species": top_species,
             "spatial_grid": [{"lat": x["lat"], "lon": x["lon"], "observations": x["count"]} for x in spatial]},
    "noaa": {"historical_rows": count_rows(noaa_silver),
             "mean_c": noaa_silver.agg(F.avg("wtmp_c")).first()[0],
             "minimum_c": noaa_silver.agg(F.min("wtmp_c")).first()[0],
             "maximum_c": noaa_silver.agg(F.max("wtmp_c")).first()[0], "daily": noaa_daily},
    "quality": {"obis_rejected_rows": count_rows(obis_rejected), "noaa_rejected_rows": count_rows(noaa_rejected),
                "wtmp_missing_rows": noaa_silver.where(F.col("wtmp_c").isNull()).count(),
                "reasons": [r.asDict(recursive=True) for r in quality.collect()]},
    "bronze": {"obis_source_pages": obis_page_count, "noaa_source_archives": noaa_archive_count},
}
if metadata_quality is not None:
    summary["obis"]["dataset_metadata_coverage"] = [r.asDict(recursive=True) for r in metadata_quality.collect()]
request = urllib.request.Request(API_URL + "/internal/batch/indicators",
    data=json.dumps({"summary": summary}, default=str).encode("utf-8"),
    headers={"Content-Type": "application/json"}, method="POST")
with urllib.request.urlopen(request, timeout=60) as response:
    if response.status < 200 or response.status >= 300:
        raise RuntimeError("Cassandra serving API returned HTTP " + str(response.status))
print("MarineWatch additive batch finished; result summary served through Cassandra.")
spark.stop()

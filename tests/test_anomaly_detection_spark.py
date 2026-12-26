"""Spark test data is synthetic and is only used for the anomaly unit-test assertions."""
import sys
from datetime import datetime, timedelta

from pyspark.sql import SparkSession, types as T

sys.path.insert(0, "/opt/marinewatch/jobs/streaming")
from anomaly_detection import detect_temperature_anomalies

spark = SparkSession.builder.appName("MarineWatch anomaly unit test").master("local[2]").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
schema = T.StructType([
    T.StructField("station_id", T.StringType(), False),
    T.StructField("event_id", T.StringType(), False),
    T.StructField("observed_at", T.TimestampType(), False),
    T.StructField("wtmp_c", T.DoubleType(), True),
])
start = datetime(2024, 1, 1)
values = [20.0] * 12 + [40.0, None, 5.0, 23.0]
rows = [("42001", "TEST-{}".format(i), start + timedelta(hours=i), value) for i, value in enumerate(values)]
alerts = detect_temperature_anomalies(spark.createDataFrame(rows, schema), minimum_history=8).collect()
types = {row.anomaly_type for row in alerts}
assert {"unusually_high", "missing_wtmp", "unusually_low", "rapid_change"}.issubset(types), types
assert all(row.event_id.startswith("TEST-") for row in alerts), "Only labeled unit-test data should be present"
print("PASS synthetic unit-only assertions: {} alert rows, types={}".format(len(alerts), sorted(types)))
spark.stop()

"""Explainable WTMP alerts; these are statistical/data-quality alerts, not ecology claims."""
from pyspark.sql import DataFrame, Window, functions as F


def detect_temperature_anomalies(
    events: DataFrame,
    window_size: int = 24,
    minimum_history: int = 12,
    low_c: float = 10.0,
    high_c: float = 32.0,
    z_threshold: float = 3.0,
    rapid_change_c: float = 2.0,
) -> DataFrame:
    """Return one alert row per event that meets a configured, explainable rule.

    `events` needs station_id, event_id, observed_at and wtmp_c. The rolling
    reference uses only earlier observations for that station and does not
    assume missing WTMP values are zero.
    """
    history = Window.partitionBy("station_id").orderBy("observed_at").rowsBetween(-window_size, -1)
    ordered = Window.partitionBy("station_id").orderBy("observed_at")
    anomaly_type = (
        F.when(F.col("wtmp_c").isNull(), F.lit("missing_wtmp"))
         .when(F.col("wtmp_c") > F.lit(high_c), F.lit("unusually_high"))
         .when(F.col("wtmp_c") < F.lit(low_c), F.lit("unusually_low"))
         .when((F.col("rolling_n") >= minimum_history) & (F.col("z_score") >= z_threshold), F.lit("high_z_score"))
         .when((F.col("rolling_n") >= minimum_history) & (F.col("z_score") <= -z_threshold), F.lit("low_z_score"))
         .when(F.abs(F.col("wtmp_c") - F.col("previous_temperature")) >= rapid_change_c, F.lit("rapid_change"))
    )
    analyzed = (events
        .withColumn("rolling_mean", F.avg("wtmp_c").over(history))
        .withColumn("rolling_stddev", F.stddev_samp("wtmp_c").over(history))
        .withColumn("rolling_n", F.count("wtmp_c").over(history))
        .withColumn("previous_temperature", F.lag("wtmp_c", 1).over(ordered))
        .withColumn("z_score", F.when(F.col("rolling_stddev") > 0,
                                      (F.col("wtmp_c") - F.col("rolling_mean")) / F.col("rolling_stddev")))
        .withColumn("anomaly_type", anomaly_type)
        .where(F.col("anomaly_type").isNotNull())
        .withColumn("detection_timestamp", F.current_timestamp())
        .select("station_id", F.col("observed_at").alias("observation_timestamp"),
                F.col("wtmp_c").alias("temperature"), "rolling_mean", "z_score",
                "anomaly_type", "detection_timestamp", "event_id"))
    return analyzed

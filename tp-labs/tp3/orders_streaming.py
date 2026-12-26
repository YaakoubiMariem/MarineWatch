"""Lab-only Kafka -> 30-second aggregate -> Iceberg streaming example."""
import argparse
from pyspark.sql import SparkSession, functions as F, types as T

p = argparse.ArgumentParser()
p.add_argument('--brokers', required=True, help='Use only the TP3 Kafka cluster')
p.add_argument('--checkpoint', required=True, help='Dedicated TP3 checkpoint directory')
p.add_argument('--warehouse', required=True, help='Dedicated TP3 Iceberg warehouse/catalog')
a = p.parse_args()
schema = T.StructType([T.StructField('event_time', T.TimestampType()), T.StructField('city', T.StringType()), T.StructField('amount', T.DoubleType())])
spark = (SparkSession.builder.appName('tp3-orders-stream').config('spark.sql.extensions','org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions').config('spark.sql.catalog.lab','org.apache.iceberg.spark.SparkCatalog').config('spark.sql.catalog.lab.type','hadoop').config('spark.sql.catalog.lab.warehouse',a.warehouse).getOrCreate())
spark.sql('CREATE NAMESPACE IF NOT EXISTS lab.lab3')
stream = (spark.readStream.format('kafka').option('kafka.bootstrap.servers',a.brokers).option('subscribe','orders').option('startingOffsets','earliest').load().select(F.from_json(F.col('value').cast('string'),schema).alias('x')).select('x.*'))
result = stream.withWatermark('event_time','2 minutes').groupBy(F.window('event_time','30 seconds'),'city').agg(F.sum('amount').alias('revenue'))
(result.writeStream.format('iceberg').outputMode('append').option('path','lab.lab3.orders_stream').option('checkpointLocation',a.checkpoint).start().awaitTermination())

"""TP3 RDD/DataFrame restaurant aggregation; requires official course CSVs."""
import sys
from pyspark.sql import SparkSession, functions as F

if len(sys.argv) != 3:
    raise SystemExit("usage: restaurant_orders.py ORDERS.csv RESTAURANTS.csv")

spark = SparkSession.builder.appName("tp3-restaurant-orders").getOrCreate()
orders = spark.read.option("header", True).option("inferSchema", True).csv(sys.argv[1])
restaurants = spark.read.option("header", True).option("inferSchema", True).csv(sys.argv[2])
o = {c.lower(): c for c in orders.columns}
r = {c.lower(): c for c in restaurants.columns}
order_id = o.get("restaurant_id") or o.get("restaurantid")
qty = o.get("quantity") or o.get("qty")
price = o.get("price") or o.get("unit_price")
rid = r.get("id") or r.get("restaurant_id") or r.get("restaurantid")
city = r.get("city") or r.get("name")
if not all((order_id, qty, price, rid, city)):
    raise SystemExit("CSV schema mismatch; inspect official headers before mapping columns")
joined = orders.join(restaurants, orders[order_id] == restaurants[rid])
revenue = joined.withColumn("revenue", F.col(qty) * F.col(price)).groupBy(restaurants[city].alias("city")).agg(F.sum("revenue").alias("revenue"))
revenue.orderBy(F.desc("revenue")).show(3, truncate=False)
# RDD counterpart over already joined rows: (city, revenue) -> sum.
rdd = joined.select(restaurants[city], F.col(qty) * F.col(price)).rdd.map(lambda row: (str(row[0]), float(row[1] or 0))).reduceByKey(lambda a, b: a + b)
for row in rdd.takeOrdered(3, key=lambda item: -item[1]):
    print(row)
spark.stop()

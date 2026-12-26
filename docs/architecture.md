# Architecture MarineWatch

## Flux batch Lakehouse

```mermaid
flowchart LR
  OBIS[OBIS API v3<br/>Gulf marine polygon, 2000–2004] --> Raw[data/raw/obis<br/>JSON API original]
  NDBC[NDBC station 42001<br/>stdmet 2000–2004] --> Raw2[data/raw/noaa<br/>gzip original]
  Raw --> HDFS[HDFS raw zone]
  Raw2 --> HDFS
  HDFS --> MR[Hadoop Streaming<br/>species by year]
  HDFS --> Spark[Spark batch]
  Spark --> Iceberg[Iceberg tables<br/>mw.silver / mw.gold]
  ExistingIceberg[Validated batch Iceberg tables] --> Export[Read-only dashboard metrics export]
  Export --> API[FastAPI]
  Iceberg --> Hive[Hive Metastore / HiveServer2]
  API --> UI[Streamlit dashboard]
```

## Flux Lambda

```mermaid
flowchart LR
  NOAA[NDBC rolling 42001.txt] --> Poll[5-minute poller<br/>high-water timestamp]
  Poll --> Kafka[Kafka topic<br/>noaa-42001-observations]
  Kafka --> Consumer[Kafka consumer]
  Consumer --> Cassandra[Cassandra<br/>station + observation time]
  Kafka --> SS[Spark Structured Streaming<br/>watermark + dedup]
  SS --> Bronze[Iceberg Bronze<br/>raw Kafka value + offset]
  SS --> Silver[Iceberg Silver<br/>validated typed observations]
  SS --> Gold[Iceberg Gold<br/>15-minute windows + WTMP alerts]
  SS --> API[Internal metrics API]
  API --> CassandraMetrics[Cassandra<br/>window metrics + alerts]
  Cassandra --> API[FastAPI] --> UI[Streamlit dashboard]
  CassandraMetrics --> API
```

The poller bootstraps its high-water mark without sending old rows. Each Kafka send is awaited before the high-water file advances. The Python consumer disables auto-commit and commits a single offset only after Cassandra acknowledges its upsert. Cassandra’s primary key makes a repeated station/timestamp idempotent. Spark uses independent persistent checkpoints for Bronze, Silver and window aggregation. The rolling NDBC file can omit observations between polls; the dashboard describes captured rows and does not claim a lossless push feed.

## Service layout

| Service | Compose profile | Role | Host endpoint |
|---|---|---|---|
| HDFS NameNode/DataNode | default | Durable distributed raw/staging storage | 19870, 19864 |
| Spark master/worker | default | Distributed transformation | 18080, 17077, 18081 |
| Kafka KRaft | default | Event transport | 19092 |
| Cassandra | default | Low-latency streaming observations | 19042 |
| FastAPI | default | Summary, source inventory, service status | 18001 |
| Streamlit | default | Project dashboard | 18501 |
| YARN ResourceManager/NodeManager/HistoryServer | `mapreduce` | MapReduce scheduling and history | 18088, 18042, 18188 |
| Postgres/Hive Metastore/HiveServer2 | `batch` | Catalogue Iceberg et accès SQL à l’entrepôt | 19083, 11000, 11002 |
| NOAA producer/consumer | `streaming` | Poll newly seen NDBC data, publish Kafka and idempotently persist it | no host port |
| Spark Structured Streaming | `streaming` | Parse Kafka, apply watermark/dedup, write Iceberg and forward metrics | checkpoint in `state/` |

The Compose project is `marinewatch` and its network is `marinewatch-net`. The six persisted volumes are declared external with their exact existing physical names (`marinewatch-codex_*`) so the project rename cannot silently create empty replacements. Profiles make high-memory batch services opt-in because a different Hadoop/Hive/Spark stack is also active on this workstation. The Hadoop and Cassandra cluster identifiers remain unchanged.


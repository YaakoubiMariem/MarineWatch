# Rapport de migration du nom Docker — MarineWatch

Date d’exécution : 26 décembre 2026. Dossier : `C:\Users\USER\Documents\MarineWatch`.

## Résultat

Le projet Compose est maintenant `marinewatch`, son réseau est `marinewatch-net` et ses nouveaux conteneurs utilisent le préfixe `marinewatch-`. Le déploiement emploie explicitement les six volumes physiques existants, déclarés comme externes. Les contrôles de données après reprise ont retrouvé HDFS, les tables Iceberg/Hive, les offsets/topics Kafka, les observations Cassandra et les checkpoints Spark.

Aucun volume, ancien conteneur, image existante, fichier OBIS/NOAA, table Iceberg ou résultat MapReduce n’a été supprimé. La commande `down -v` et les commandes prune n’ont pas été exécutées.

## Inventaire préalable et correspondance des volumes

L’inventaire `docker volume ls`, `docker volume inspect` et `docker inspect` a confirmé les volumes existants, leur chemin Docker et leur montage dans les conteneurs actuels. Les conteneurs du nouveau projet utilisent les mêmes noms physiques :

| Volume logique Compose | Nom physique existant | Ancien conteneur → destination | Nouveau conteneur → destination |
|---|---|---|---|
| `hdfs_namenode` | `marinewatch-codex_hdfs_namenode` | `marinewatch-codex-namenode-1` → `/hadoop/dfs/name` | `marinewatch-namenode-1` → `/hadoop/dfs/name` |
| `hdfs_datanode` | `marinewatch-codex_hdfs_datanode` | `marinewatch-codex-datanode-1` → `/hadoop/dfs/data` | `marinewatch-datanode-1` → `/hadoop/dfs/data` |
| `mapreduce_history` | `marinewatch-codex_mapreduce_history` | `marinewatch-codex-historyserver-1` → `/hadoop/yarn/timeline` | `marinewatch-historyserver-1` → `/hadoop/yarn/timeline` |
| `metastore_db` | `marinewatch-codex_metastore_db` | `marinewatch-codex-metastore-db-1` → `/var/lib/postgresql/data` | `marinewatch-metastore-db-1` → `/var/lib/postgresql/data` |
| `kafka_data` | `marinewatch-codex_kafka_data` | `marinewatch-codex-kafka-1` → `/var/lib/kafka/data` | `marinewatch-kafka-1` → `/var/lib/kafka/data` |
| `cassandra_data` | `marinewatch-codex_cassandra_data` | `marinewatch-codex-cassandra-1` → `/var/lib/cassandra` | `marinewatch-cassandra-1` → `/var/lib/cassandra` |

All six are `external: true` in `docker-compose.yml`. If a physical name is absent, Compose will fail rather than create a replacement volume. Kafka’s Docker Desktop secrets/config anonymous mounts are separate from its data volume and are not project data volumes.

## Project and container names

- Ancien projet : `marinewatch-codex`.
- Nouveau projet : `marinewatch` (`name:` in Compose and `-p marinewatch` in commands).
- Nouveau réseau : `marinewatch-net`; existing `marinewatch-codex-net` was left untouched with the retained old containers.
- New service containers: `marinewatch-api-1`, `marinewatch-cassandra-1`, `marinewatch-dashboard-1`, `marinewatch-datanode-1`, `marinewatch-historyserver-1`, `marinewatch-hive-metastore-1`, `marinewatch-hive-server-1`, `marinewatch-kafka-1`, `marinewatch-metastore-db-1`, `marinewatch-namenode-1`, `marinewatch-noaa-consumer-1`, `marinewatch-noaa-producer-1`, `marinewatch-nodemanager-1`, `marinewatch-resourcemanager-1`, `marinewatch-spark-master-1`, `marinewatch-spark-worker-1`, `marinewatch-structured-streaming-1`.
- All old `marinewatch-codex-*` containers remain present in Docker as stopped containers; no old container was removed.

Hadoop `CLUSTER_NAME` and Cassandra `CASSANDRA_CLUSTER_NAME` remain `marinewatch-codex`, intentionally. Cassandra reports that cluster name after migration. The existing Kafka KRaft `CLUSTER_ID` remains `MkU3OEVBNTcwNTJENDM2Qk`. Existing image names such as `marinewatch-codex-hive` and `marinewatch-codex-nodemanager` remain as image references; these are image names, not the Compose project or container names. The project-scoped API, producer, consumer and dashboard image tags were built as `marinewatch-*`; the previous images were not removed.

## Procédure exécutée

1. Inventorié les services, six volumes, noms physiques, destinations, réseau et versions de Docker.
2. Vérifié l’accès aux données HDFS/Hive, Kafka, API et dashboard avant arrêt.
3. Déclaré les six volumes existants comme volumes externes avec leurs noms physiques exacts; défini le projet `marinewatch` et le réseau `marinewatch-net`.
4. Validé `docker compose -p marinewatch config` et la configuration cumulant les profils `mapreduce`, `batch`, `streaming`.
5. Exécuté `docker compose -p marinewatch-codex --profile mapreduce --profile batch --profile streaming stop`. Aucun `down` ou retrait de conteneur n’a eu lieu.
6. Démarré les services avec `docker compose -p marinewatch --profile mapreduce --profile batch --profile streaming up -d`.
7. Contrôlé les nouveaux montages et les données, les connexions des services, puis exécuté `scripts/test_project.ps1` sous `-p marinewatch`.

## Vérifications après migration

| Service / donnée | Vérification après reprise | Résultat |
|---|---|---|
| Compose | `docker compose -p marinewatch ps` | Tous les services attendus sont `Up` |
| Réseau | `docker network inspect marinewatch-net` | Présent, services rattachés |
| HDFS | `hdfs dfs -count /marinewatch/raw/obis/api_pages` | 54 fichiers, 1 082 640 124 octets |
| Checkpoint Spark | `hdfs dfs -count /warehouse/marinewatch/checkpoints` | Présent, 427 répertoires, 1 467 fichiers, 80 533 octets au contrôle |
| Iceberg/Hive batch | Requêtes `COUNT(*)` | OBIS Silver 263 175; species/year Gold 5 055; NOAA Silver 43 798 |
| Iceberg/Hive streaming | Requêtes `COUNT(*)` | Bronze 33; Silver 32; fenêtres Gold 20; alertes Gold 3 |
| Kafka | Sujet `noaa-42001-observations`, partition 0 | Présent avec leader 1; KRaft Cluster ID inchangé |
| Cassandra | `system.local` et table `marinewatch.noaa_42001` | cluster `marinewatch-codex`; 35 observations |
| API | `GET /health` | `ok` |
| Dashboard | HTTP localhost:18501 | 200 |
| Spark UI | HTTP localhost:18080 | 200 |
| YARN ResourceManager | HTTP localhost:18088/ws/v1/cluster/info | 200 |
| Tests | `scripts/test_project.ps1` | PASS; 6 tests Kafka, tests Spark des 4 types d’alerte, contrôles de services et tables batch |

Les checkpoints ont augmenté de 80 487 à 80 533 octets entre la mesure avant et après, cohérent avec la reprise du flux. Le nombre de fichiers OBIS HDFS et les lignes batch/streaming Hive sont restés accessibles avec les mêmes valeurs. Les données Cassandra sont consultables après reprise.

## Problèmes et notes observés

- Lors du premier contrôle immédiatement après `up`, HiveServer2 refusait encore les connexions pendant son initialisation. Après son démarrage normal, les sept requêtes Hive ont réussi avec les comptes indiqués.
- `docker compose stop` a arrêté les services, mais certains anciens conteneurs ont un code de sortie 137 (arrêt forcé après expiration du délai Docker), d’autres 143 ou 0. Les anciens conteneurs restent présents et arrêtés. Les volumes sont intacts et les nouveaux services ont relu les comptes, IDs et données attendus; aucune perte n’a été observée.
- Aucun changement n’a été fait au nom de cluster Hadoop/Cassandra ou à la configuration Kafka KRaft pour obtenir le préfixe de conteneur souhaité.

## Documentation mise à jour

`docker-compose.yml`, `README.md`, `docs/architecture.md`, `docs/operations.md`, `docs/streaming.md`, `docs/testing.md`, `docs/anomaly_detection.md`, `scripts/submit_mapreduce.ps1`, `scripts/submit_spark_batch.ps1`, `scripts/start_streaming.ps1`, `scripts/test_project.ps1` et `scripts/export_dashboard_metrics.ps1` utilisent le projet `marinewatch` dans leurs commandes Compose. Les seules occurrences restantes de `marinewatch-codex` correspondent aux noms physiques des volumes à préserver, aux noms d’images déjà bâties et aux identifiants inchangés des clusters Hadoop/Cassandra.

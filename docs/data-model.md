# Modèle de données

## Acquisition originale

Les 54 réponses de l’API OBIS restent des objets JSON complets et inchangés. Leur manifeste conserve l’ordre de pagination, les UUID de bord, le nombre de lignes, la taille et le SHA-256. Les cinq fichiers NOAA historiques restent au format gzip source; l’instantané `42001.txt` est séparé des archives. Les fichiers de `data/raw/` restent les sources canoniques.

## Lakehouse batch existant

| Table | Couche | Contenu |
|---|---|---|
| `mw.silver.obis_occurrences` | Silver | Occurrences aplaties des jeux admis par la règle documentée de citation/droits |
| `mw.gold.obis_species_year` | Gold | Comptes par année et nom scientifique |
| `mw.silver.noaa_42001_hourly` | Silver | Cinq années historiques normalisées; sentinelles manquantes converties en `NULL` |
| `mw.gold.noaa_42001_yearly` | Gold | Nombre de mesures et moyenne annuelle WTMP en °C |

Les 29 datasets dont les citations ou droits sont incomplets restent hors de ces tables, sans retrait des sources brutes. Ces tables batch validées ne sont pas remplacées par le streaming. `jobs/export_dashboard_metrics.py` les lit sans écriture et prépare `reports/dashboard/batch_metrics.json` pour le dashboard.

## Lakehouse streaming additif

| Table | Couche | Clé logique | Contenu |
|---|---|---|---|
| `mw.bronze.noaa_kafka_raw_stream` | Bronze | topic + partition + offset | valeur JSON source, clé Kafka, horodatage Kafka et date d’ingestion |
| `mw.silver.noaa_42001_stream_events` | Silver | `event_id` dérivé de station + date de mesure | observation typée, valeurs manquantes en `NULL`, provenance Kafka |
| `mw.gold.noaa_42001_stream_windows` | Gold | station + début de fenêtre | compte, WTMP moyen/minimum/maximum, nombres valides et manquants |
| `mw.gold.noaa_42001_wtmp_anomalies` | Gold | `event_id` | alertes statistiques ou de qualité WTMP |

Les fenêtres utilisent 15 minutes par défaut et un watermark de retard de 20 minutes par défaut. Les checkpoints persistent dans HDFS sous `/warehouse/marinewatch/checkpoints/`. Les écritures Gold sont des MERGE idempotents sur leurs clés; Bronze conserve la provenance Kafka. Une alerte est un signal statistique/de qualité, pas une conclusion écologique.

La table `bronze.noaa_kafka_raw` est un artefact antérieur conservé intact; les nouvelles données vont dans `bronze.noaa_kafka_raw_stream`.

## Cassandra

- `marinewatch.noaa_42001` : message NDBC, clé station + horodatage.
- `marinewatch.noaa_42001_window_metrics` : indicateurs par station + début de fenêtre.
- `marinewatch.noaa_42001_anomalies` : alertes par station + horodatage + type.

Le consommateur Python écrit une observation avant de valider exactement son offset. Spark Structured Streaming envoie les métriques et alertes à l’API interne, qui les écrit dans Cassandra avec des clés idempotentes.

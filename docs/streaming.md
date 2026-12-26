# Pipeline de streaming NDBC

## Ajout CDC en attente de test

Le profil facultatif `simulation` utilise le topic `noaa-42001-simulated`, un producteur qui marque chaque événement avec `source_type=simulation` et un consommateur dédié vers le keyspace `marinewatch_simulation`. Ce chemin ne rejoint pas `noaa-42001-observations` ni le keyspace `marinewatch`. Le dashboard interroge séparément `/api/noaa/simulation`.

Les sorties temps réel restent la table Bronze/Silver/Gold existante; la batch additive introduit ses propres tables `*_curated`. Le code a été modifié, mais ces nouveaux chemins n’ont pas été testés en runtime. Les derniers chiffres en dessous restent les résultats historiques de 20:42 UTC le 26-12-2026.

## Flux réel

Le producteur lit le fichier roulant officiel `https://www.ndbc.noaa.gov/data/realtime2/42001.txt`. Au premier lancement, il persiste un high-water mark et ne rejoue pas les lignes déjà présentes. Ensuite il attend l’accusé de réception de chaque message Kafka (`acks=all`, retries, une requête en vol) avant de remplacer atomiquement le high-water mark. Kafka-python ne fournit pas l’option d’idempotence du producteur Java; une réponse réseau ambiguë peut donc entraîner une répétition. La clé stable `42001|timestamp` et les upserts Cassandra/MERGE Iceberg rendent les sorties idempotentes.

Le consommateur Python écrit la mesure dans `marinewatch.noaa_42001`, puis valide explicitement l’offset exact. `enable_auto_commit=False`; en cas d’échec Cassandra ou commit, il retente le même message. La clé Cassandra `(station_id, observed_at)` rend une répétition idempotente.

## Spark Structured Streaming

`jobs/streaming/noaa_structured_streaming.py` lit `noaa-42001-observations` avec un schéma JSON explicite, convertit l’horodatage et les mesures, transforme `MM`/sentinelles en `NULL`, écarte les station IDs autres que 42001 et les dates invalides, puis déduplique la clé station/horodatage avec watermark de 20 minutes. Les valeurs WTMP absentes restent visibles pour le contrôle de qualité.

| Sortie | Checkpoint | Règle |
|---|---|---|
| `mw.bronze.noaa_kafka_raw_stream` | `/warehouse/marinewatch/checkpoints/bronze_stream` | Valeur brute, topic/partition/offset, clé et ingestion |
| `mw.silver.noaa_42001_stream_events` | `/warehouse/marinewatch/checkpoints/events` | Événements valides/dédupliqués; MERGE sur event_id |
| `mw.gold.noaa_42001_stream_windows` | `/warehouse/marinewatch/checkpoints/windows` | Fenêtres 15 minutes; MERGE sur station/début |
| `mw.gold.noaa_42001_wtmp_anomalies` | checkpoint events | Alertes statistiques/de qualité; MERGE sur event_id |

Les fenêtres achevées et les alertes sont envoyées par l’API interne vers Cassandra pour la lecture rapide du dashboard. Iceberg reste la conservation analytique. Les checkpoints vivent sous `/warehouse/marinewatch/checkpoints/` dans le volume HDFS nommé et survivent au redémarrage des services. Ne pas effacer ces checkpoints pour une reprise normale.

## Démarrage et contrôle PowerShell

```powershell
.\scripts\start_streaming.ps1
& $docker compose -p marinewatch ps noaa-producer noaa-consumer structured-streaming
& $docker compose -p marinewatch logs --tail 100 structured-streaming noaa-producer noaa-consumer
Invoke-RestMethod http://localhost:18001/api/kafka/status
Invoke-RestMethod http://localhost:18001/api/noaa/live
Invoke-RestMethod http://localhost:18001/api/noaa/window-metrics
```

Le chemin des checkpoints est `/warehouse/marinewatch/checkpoints/`. Les événements NDBC du topic existant sont des observations source réellement publiées; un replay depuis les offsets conservés reste un traitement de messages réels déjà reçus, pas une mesure capteur nouvelle.

Validation historique le 2026-12-26 : 33 lignes Bronze avec 33 coordonnées Kafka distinctes, 32 événements Silver avec 32 `event_id` distincts, 20 fenêtres Gold et 3 alertes Gold. Après correction de `TABLE_OR_VIEW_NOT_FOUND` dans les callbacks `foreachBatch`, le contrôle final de 20:42 UTC a mesuré 40 lignes Bronze/40 offsets distincts, 40 lignes Silver/40 `event_id` distincts, 25 fenêtres et 3 alertes. Le conteneur est resté actif environ 25 minutes (`RestartCount=0` depuis 20:17:27 UTC), dont l’exécution des tests; Kafka et le consumer Cassandra sont tous deux à l’offset 40 avec lag 0. Le checkpoint HDFS a été conservé. Le dernier événement de la source NDBC datait de 20:10 UTC au contrôle de 20:42 UTC : la source a environ 32 minutes de retard, malgré un lag Kafka nul. Voir `reports/final_validation_report.md`. L’ancienne table `bronze.noaa_kafka_raw` reste un artefact des premiers essais, distinct de la destination canonique.


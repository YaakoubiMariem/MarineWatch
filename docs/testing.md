# Tests et vérification

## Validation à froid isolée (non exécutée dans l’environnement actuel)

Le générateur crée `docker-compose.cold-start.yml` avec noms de projet/volumes/réseau Kafka distincts, ports hôtes décalés, et chemins `state`, `tmp` et `warehouse` distincts. Aucun volume de `marinewatch` n’est monté dans ce projet.

```powershell
.\scripts\new_cold_start_compose.ps1
docker compose -f docker-compose.cold-start.yml -p marinewatch-coldstart config
.\scripts\run_cold_start_test.ps1
```

Le test démarre le Compose froid, exécute le batch deux fois pour la déduplication et deux snapshots, vérifie qualité, Cassandra et simulateur, lit les snapshots Iceberg, redémarre Structured Streaming sans effacer les checkpoints, puis arrête les services (sans supprimer les volumes). Il n’a pas été exécuté, car le CLI Docker demandé n’est pas exécutable dans la session.

## Commande de contrôle

```powershell
.\scripts\test_project.ps1
```

Le script vérifie Compose, les tests de livraison Kafka/offset Cassandra, le module d’anomalie dans Spark, l’API, Kafka, les observations en Cassandra, l’HTTP du dashboard et les tables Iceberg batch via Hive.

## Tests unitaires

- `tests/test_kafka_delivery.py` : parsing NDBC années 2/4 chiffres, livraison Kafka confirmée, high-water non avancé sur erreur, écriture Cassandra avant commit exact, absence de commit si l’écriture échoue.
- `tests/test_anomaly_detection_spark.py` : seuils haut/bas, valeur manquante et variation rapide à l’aide de données synthétiques nommées `TEST-*`, uniquement en mémoire.

## Scénario d’intégration avec données réellement reçues

```powershell
.\scripts\start_streaming.ps1
Start-Sleep -Seconds 60
& $docker compose -p marinewatch logs --tail 100 structured-streaming
Invoke-RestMethod http://localhost:18001/api/noaa/live
Invoke-RestMethod http://localhost:18001/api/noaa/window-metrics
& $docker compose -p marinewatch exec -T hive-server /opt/hive/bin/beeline -u 'jdbc:hive2://hive-server:10000/default' --silent=true --showHeader=true -e 'SELECT COUNT(*) FROM bronze.noaa_kafka_raw_stream; SELECT COUNT(*) FROM silver.noaa_42001_stream_events; SELECT COUNT(*) FROM gold.noaa_42001_stream_windows; SELECT COUNT(*) FROM gold.noaa_42001_wtmp_anomalies;'
```

Les anciennes lignes du topic restent des mesures NDBC réellement reçues mais leur consommation par un nouveau checkpoint est un replay de messages Kafka, pas une capture capteur instantanée. Le test de reprise consiste à relever les comptes Silver, redémarrer uniquement le service `structured-streaming`, puis relire les comptes et vérifier l’absence de doublons `event_id`. Les checkpoints persistants ne doivent pas être effacés.

Validation le 2026-12-26 : suite `scripts/test_project.ps1` réussie après le correctif : 6 tests de livraison Kafka, 4 types d’alerte Spark sur données de test en mémoire, API/Kafka/Cassandra/dashboard et tables batch Hive. Le service Structured Streaming, corrigé pour utiliser la session du DataFrame avec un nom de vue par table, est resté actif environ 25 minutes (`RestartCount=0` depuis 20:17:27 UTC), y compris pendant la suite. Kafka a progressé jusqu’au prochain offset 40; Bronze contient 40 coordonnées uniques, Silver 40 IDs distincts, les fenêtres Gold 25 et les alertes 3. Au relevé de 20:42 UTC le consumer Cassandra est également à l’offset 40, lag 0; Cassandra compte 40 observations. Le checkpoint est conservé. La dernière observation publiée par le fichier NDBC était à 20:10 UTC, soit environ 32 minutes avant le relevé. Voir `reports/final_validation_report.md`.

Les critères académiques et les limites de conformité sont résumés dans `reports/rapport_academique_marinewatch.md`. Plusieurs exercices TP ne sont pas présents dans MarineWatch et ne sont pas assimilés à une conformité sur la seule base des traitements métier.


Le test à froid démarre aussi le profil Sqoop isolé : le script `run_sqoop_metadata_import.ps1` copie le manifeste compact dans PostgreSQL de test avec un upsert idempotent, l’importe vers un chemin HDFS unique, puis le charge dans `mw.bronze.obis_dataset_metadata`. La table Gold de couverture est évaluée au passage batch. Le premier essai a démarré Compose et inséré 109 métadonnées dans PostgreSQL, puis a échoué dans Sqoop (`ClassNotFoundException: obis_dataset_metadata`). Le script a été modifié pour ajouter le JAR généré au classpath Hadoop et pour permettre des relances sans effacer les lignes PostgreSQL ni les sorties HDFS précédentes. Ce correctif n’a pas encore été rejoué.

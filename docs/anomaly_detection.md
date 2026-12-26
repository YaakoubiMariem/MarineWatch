# Détection d’anomalies WTMP

Le module `jobs/streaming/anomaly_detection.py` analyse les relevés validés de 42001. Il produit des alertes explicables pour WTMP absent, température très haute/basse configurable, Z-score haut/bas (moyenne et écart-type calculés sur les observations précédentes), et variation rapide entre deux relevés.

Valeurs par défaut configurables : `WTMP_LOW_C=10`, `WTMP_HIGH_C=32`, `WTMP_Z_THRESHOLD=3`, `WTMP_RAPID_CHANGE_C=2`, historique glissant de 24 valeurs et minimum 12 valeurs pour un Z-score. Les seuils constituent un point de départ démonstratif, pas une définition écologique; l’absence de température est une alerte de qualité.

Les alertes sont écrites dans `mw.gold.noaa_42001_wtmp_anomalies` et `marinewatch.noaa_42001_anomalies`. Colonnes : station_id, observation_timestamp, temperature, rolling_mean, z_score, anomaly_type et detection_timestamp (Iceberg ajoute aussi event_id). Les écritures sont idempotentes par event_id.

Le test Spark crée uniquement des lignes étiquetées `TEST-*` dans un DataFrame de test en mémoire; il ne les publie pas dans Kafka, Cassandra, Iceberg ou les données sources. Les observations réelles NDBC sont traitées séparément par le job de streaming.

```powershell
& $docker compose -p marinewatch exec -T spark-master /opt/spark/bin/spark-submit --master 'local[2]' --driver-memory 512m /opt/marinewatch/tests/test_anomaly_detection_spark.py
Invoke-RestMethod http://localhost:18001/api/noaa/anomalies
```

Une absence d’alerte ne démontre pas l’absence d’un phénomène; une alerte statistique ne prouve pas une anomalie écologique.


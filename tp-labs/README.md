# Laboratoires académiques MarineWatch

Cet espace contient les exercices TP indépendants des données et tables scientifiques. Aucun fichier de cours n’a été reconstitué : les fichiers officiels manquants sont indiqués dans chaque TP. Les fixtures unitaires, quand il y en aura, sont explicitement réservées aux tests et ne remplacent jamais les jeux du cours.

| TP | Contenu ajouté | État des données officielles | État des tests |
|---|---|---|---|
| TP1 Hadoop/MapReduce/YARN | Sources Maven WordCount et Census, combiner et `NumPair`, scripts de lancement | `purchases.txt` et dataset Census du cours absents. UCI Adult est référencé sans téléchargement/altération. | Implémenté, compilation et jobs réels non validés. Dépendance Hadoop 3.2.1 absente du cache Maven local. |
| TP2 Hive/Sqoop/Iceberg | HQL TextFile/Parquet/ORC, table externe, partition/bucket, Iceberg v2; PostgreSQL autonome | CSV de cours absents; Sqoop absent du conteneur Hive. | Implémenté partiellement; SQL non exécuté. `postgres-compose.yml` et SQL Compose peuvent être validés statiquement. Pas de données importées. |
| TP3 Spark/Kafka | Exemple RDD/DataFrame restaurant/orders, streaming 30 s vers Iceberg, KRaft isolé à 3 nœuds/RF3 | CSV orders/restaurants officiels absents. | Code et topologie ajoutés; aucun runtime TP3 testé. Cluster non démarré pour ne pas charger davantage Docker. |
| TP4 Lambda | Correspondance Batch/Speed/Serving ajoutée dans le rapport académique et l’audit | Aucun fichier supplémentaire indiqué comme obligatoire. | Correspondance documentée; preuves techniques MarineWatch restent historiques au 26-12-2026 20:42 UTC. |

## Références de cours

- [TP1 Hadoop, MapReduce et YARN](https://mariemzaouali.github.io/2024-11-11-bigDataTp1/)
- [TP2 Hive, Hadoop et Iceberg](https://mariemzaouali.github.io/2026-11-17-bigDataTp2/)
- [TP3 Spark, Iceberg et Kafka KRaft](https://mariemzaouali.github.io/2026-12-06-bigDataTp3/)
- [TP4 Architecture Lambda](https://mariemzaouali.github.io/2025-12-09-bigDataTp4/)

Consulter les README de chaque répertoire avant toute commande. Ne pas pointer les jobs sur `/marinewatch`, `mw.*`, les checkpoints ou le topic NOAA. Le Kafka de TP3 a son propre fichier Compose, réseau et noms de volumes; son Cluster ID distinct ne remplace ni ne modifie l’ID KRaft MarineWatch.

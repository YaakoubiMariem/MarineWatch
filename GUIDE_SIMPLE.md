# GUIDE_SIMPLE.md — MarineWatch

Ce guide est un aide-mémoire personnel et ne fait pas partie de l’archive de remise.

## Le projet, simplement

MarineWatch compare les observations de biodiversité OBIS (golfe du Mexique, 2000–2004) aux mesures de la bouée NOAA/NDBC 42001. Le batch conserve les fichiers originaux en Bronze, met en forme et contrôle les lignes en Silver, puis calcule les indicateurs Gold. Spark et Iceberg gèrent les tables. Kafka transporte le flux récent et le flux simulé séparément. Cassandra sert les résultats à l’API; Streamlit interroge l’API toutes les dix secondes.

## Repères des dossiers

- `docker-compose.yml` : services, profils, réseau et volumes nommés.
- `config/` : configurations Hadoop/YARN.
- `data/raw/` : acquisitions originales à conserver. Non incluses dans le ZIP.
- `data/samples/` : petit échantillon NOAA pour inspection.
- `jobs/spark_batch.py` : ingestion Bronze, contrôles Silver, agrégats Gold.
- `jobs/streaming/` : traitements Kafka réels et simulés avec checkpoints séparés.
- `jobs/import_obis_metadata_iceberg.py` : lecture de la sortie HDFS Sqoop vers Bronze Iceberg.
- `services/api/` : API et accès Cassandra.
- `services/dashboard/` : interface Streamlit.
- `services/sqoop/` : PostgreSQL de métadonnées OBIS et image du client Sqoop.
- `scripts/` : acquisition, démarrage, vérifications, test isolé et archivage.
- `reports/` : rapports et scénario académique.
- `preflight/OBIS_pilot_query.json` : requête pilote géographique et temporelle.

Les volumes historiques sont nommés physiquement `marinewatch-codex_*`. Le Compose garde ces noms; ne pas démarrer ce projet sans contrôler le contexte Docker. Le test à froid utilise `marinewatch-coldstart_*` et des ports décalés.

## Démonstration de 10 minutes

1. **0:00–1:00** — Présenter la question métier, la période et le polygone du golfe.
2. **1:00–2:00** — Montrer l’architecture et les rôles Hadoop, Spark, Iceberg, Kafka, Cassandra et API.
3. **2:00–3:00** — Montrer les sources brutes OBIS/NOAA et expliquer les licences/citations.
4. **3:00–4:30** — Montrer les tables Bronze puis Silver, avec les rejets justifiés.
5. **4:30–5:30** — Montrer les indicateurs Gold par espèce/année et WTMP.
6. **5:30–6:30** — Montrer le fichier NOAA temps réel, le topic Kafka et les checkpoints HDFS.
7. **6:30–7:30** — Montrer les événements simulés séparément, leurs fenêtres et alertes.
8. **7:30–8:30** — Montrer l’API Cassandra et le tableau de bord qui se rafraîchit en 10 s.
9. **8:30–9:15** — Montrer deux snapshots Iceberg et une lecture Time Travel.
10. **9:15–10:00** — Résumer mesures, limites et pistes de suite.

Ne présenter comme résultat exécuté que ce qui a été effectivement validé. Dans l’environnement de finalisation, le test Compose à froid n’a pas pu démarrer, car le chemin Docker Desktop demandé ne contenait pas de CLI accessible.

## Questions possibles

**Pourquoi Bronze conserve-t-il le brut?** Pour préserver la provenance et permettre de rejouer les transformations.

**À quoi sert Silver?** À typer, dédupliquer, contrôler les coordonnées et dates, et expliquer les rejets.

**Pourquoi séparer le simulé?** Pour éviter de confondre une démonstration avec les observations NOAA réelles; topic, keyspace, tables, endpoints et étiquettes sont distincts.

**Comment éviter les doublons au redémarrage?** Identifiants déterministes, MERGE idempotents et checkpoints HDFS persistants; cela doit être confirmé par le test à froid complet.

**Que signifie Time Travel?** Relire un snapshot antérieur d’une table Iceberg à partir de son identifiant ou de son horodatage.

**Pourquoi Sqoop?** C’est une démonstration du transfert relationnel PostgreSQL vers HDFS; les métadonnées contribuent à un indicateur Gold de couverture des droits/citations.

**La plateforme a-t-elle passé le test isolé?** La dernière sortie fournie finit par `PASS` et confirme Sqoop, le batch, Cassandra/API, le simulateur marqué, Iceberg Time Travel et la présence des checkpoints après reprise. Elle ne prouve pas que les volumes isolés étaient vierges lors de cette dernière exécution; ne pas la présenter comme preuve d’un démarrage depuis stockage vide.

**Quelles limites restent?** Le PDF académique doit être régénéré; la preuve coldstart est une sortie console utilisateur et les volumes isolés existaient déjà. La suite affiche une numérotation incohérente. Les tests de charge prolongés et la topologie Kafka multi-broker restent hors périmètre de cette preuve.

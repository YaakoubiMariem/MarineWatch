# TP2 — Hive, formats, partitionnement, Sqoop et Iceberg

Ce laboratoire est séparé du schéma métier `mw`. Les commandes d’écriture ciblent uniquement la base Hive `tp2_lab`. Ne jamais appliquer les exemples de rollback à `mw.*`.

## Prérequis et limites vérifiés

- Les fichiers de cours `customers.csv`, `order_detail.csv` et `restaurant_detail.csv` ne sont pas présents dans le projet; les manipulations qui les chargent restent bloquées.
- Sqoop n’est pas installé dans l’image Hive disponible. `sqoop version` doit donc échouer actuellement; le script `scripts/check-sqoop.ps1` s’arrête sans importer.
- L’image Hive et les formats Iceberg réellement disponibles dépendent de la configuration du metastore. Les scripts ci-dessous sont préparés, mais aucune exécution n’est revendiquée ici.
- Le conteneur PostgreSQL du metastore ne doit pas servir de source d’exercice. `postgres-compose.yml` décrit une base dédiée, un volume distinct et un port 15432; elle n’est pas démarrée automatiquement.

## Exercices SQL

Depuis le conteneur Hive, exécuter les fichiers dans l’ordre en adaptant uniquement le chemin du client Hive à l’image : `01_formats_jobs.hql` démontre TextFile, Parquet et ORC avec la ligne d’exemple publiée dans le TP; `02_partition_bucket.hql` contient le patron de partition dynamique et de bucketing pour le CSV officiel; `03_iceberg_lab.hql` crée une table pédagogique Iceberg v2 et illustre snapshots, lecture temporelle et rollback sur cette seule table.

Les scripts utilisent `tp2_lab`. Avant exécution, vérifier que le schéma n’existe pas déjà ou inspecter ses objets; ne pas supprimer un schéma préexistant.

## PostgreSQL/Sqoop

`postgres-compose.yml` est autonome et n’est pas inclus dans le Compose principal. `postgres/init/001_schema.sql` crée un schéma vide d’exercice. Il faut fournir les CSV officiels puis vérifier Sqoop et la connectivité avant un import. Le préflight s’arrête si le binaire Sqoop manque ou si le CSV manque.

## État

Les fichiers de lab et commandes sont fournis. Faute de jeux officiels et de Sqoop, les imports et calculs exacts du TP ne sont pas validés. Aucun contenu de commandes restaurant n’est fabriqué.

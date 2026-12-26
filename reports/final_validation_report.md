# Validation finale technique — MarineWatch

## Addendum de livraison CDC (26-12-2026 22:02 UTC)

### Résultat de la session

La sauvegarde pré-modification a été déplacée hors du projet vers `C:\Users\USER\Documents\MarineWatch_backup_pre_step1_20261226`; elle contient 152 fichiers et 1 085 808 954 octets. Aucun conteneur, volume ou fichier brut n’a été supprimé.

Le CLI Docker demandé (`$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe`) n’a pas pu être exécuté : PowerShell indique que ce chemin n’est pas reconnu comme exécutable dans cette session. `docker volume ls`, `docker compose config`, aucun démarrage, et aucun test runtime n’ont donc été exécutés. L’absence d’un résultat de commande n’est pas interprétée comme un succès.

### Changements de fichiers présents, non validés en runtime

- `docker-compose.yml` ne déclare plus `external: true` pour les six volumes; leurs valeurs `name:` sont inchangées et restent `marinewatch-codex_*`. Le projet n’a pas été démarré après cette modification.
- `jobs/spark_batch.py` a été remplacé par un pipeline additif : tables Iceberg brutes pour fichiers OBIS et gzip NOAA, contrôles Silver (dates, coordonnées, polygone, droits/citations, doublons), tables de rejet par motif, indicateurs Gold et POST d’un résumé à l’API pour Cassandra. Il n’a pas été compilé ni lancé.
- L’API dispose d’une route Cassandra pour les indicateurs batch; le dashboard la lit et utilise un fragment Streamlit à 10 secondes. Aucun endpoint n’a été vérifié.
- Les services de simulation utilisent `noaa-42001-simulated` et `marinewatch_simulation.noaa_events`; ils restent séparés de la source et du keyspace réels. Ils n’ont pas été démarrés.
- `docker-compose.cold-start.yml` a été généré avec six volumes neufs, ports décalés de 10 000, réseau distinct, Cluster ID distinct et chemins locaux séparés pour `state`, `tmp` et `warehouse`. La syntaxe Compose n’a pas été validée par Docker.
- Scripts de contrôle Iceberg snapshots/Time Travel, qualité batch et orchestration du démarrage à froid ajoutés; non exécutés.

### Tests exécutés

| Contrôle | Résultat réel |
|---|---|
| Sauvegarde | PASS : Robocopy exit 1 (copie terminée sans erreur); 152 fichiers et même taille source/copie. |
| Génération du Compose froid | PASS au niveau du script PowerShell : fichier créé et contrôle textuel des noms/ports distincts. Ce n’est pas un test YAML/Compose. |
| Analyse statique des scripts PowerShell | PASS : tous les fichiers `scripts/*.ps1` sont acceptés par le parseur PowerShell. |
| Analyse syntaxique JavaScript du rendu | PASS : `node --check scripts/render_academic_report.js`. |
| Volumes Compose principaux | PASS statique : 0 `external: true`; les six valeurs physiques sont identiques à la sauvegarde. Cela ne prouve pas que le daemon peut les rattacher. |
| ZIP préliminaire | PASS : 59 entrées, 109 712 octets, 0 entrée interdite selon le contrôle; contient un échantillon NOAA et le pilote OBIS, exclut backup/tp-labs/data brute/state/tmp/warehouse; le PDF n’est pas inclus et `reports/PDF_PENDING.md` l’explique. |
| Docker CLI, `volume ls`, `compose config` | BLOQUÉ : chemin Docker non exécutable. |
| Python/Spark/API/Cassandra/Streamlit et test à froid | NON TESTÉ : aucun runtime Docker ou interpréteur Python local disponible. |
| PDF final régénéré / contrôle visuel | BLOQUÉ : tentative Edge headless a échoué (pipe/plugin et GPU refusés); aucun fichier candidat frais n’a été créé. Le SHA-256 du PDF courant est identique à la sauvegarde pré-modification, donc il n’a pas changé et ne reflète pas les changements récents. `pdftoppm` a rendu les 3 pages de l’ancien PDF seulement. |

Les nombres de runtime antérieurs dans ce rapport restent des résultats historiques du 26-12-2026 à 20:42 UTC; ils ne valident pas ces nouveaux fichiers.

État mesuré le 26 décembre 2026. Périmètre inchangé : OBIS 2000–2004 dans le polygone marin du Golfe du Mexique, NDBC 42001, Lakehouse + Lambda. Aucun téléchargement massif n’a été lancé durant cette finalisation; aucun brut, table existante, volume, conteneur, image ou ancien projet n’a été supprimé.

## Résultats de validation

| Contrôle | Résultat mesuré | État |
|---|---:|---|
| Données brutes réelles OBIS + NOAA (inventaire existant) | 1 084 128 465 octets | Seuil 100 Mo dépassé |
| Tables batch OBIS Silver | 263 175 lignes | OK |
| Table batch espèces/année Gold | 5 055 lignes | OK |
| NOAA historique Silver | 43 798 lignes | OK |
| NOAA annuel Gold | 5 lignes | OK |
| Streaming Bronze canonique | 33 lignes, 33 coordonnées topic/partition/offset distinctes | OK |
| Streaming Silver | 32 lignes, 32 `event_id` distincts | OK |
| Fenêtres streaming Gold | 20 | OK |
| Alertes WTMP Gold/Cassandra | 3 | OK |
| Tests Kafka | 6/6 | OK |
| Tests Spark anomalies | 4 types reconnus sur données de test en mémoire | OK |
| API, Kafka, Cassandra live, dashboard HTTP et Compose | Tous contrôlés | OK |
| Reprise streaming avec checkpoint HDFS conservé | Comptes disponibles et pas de doublons constatés | OK |

Les 3 alertes observées portent sur 2 écarts statistiques de température WTMP et 1 mesure WTMP manquante. Les événements réels NDBC passés par Kafka au contrôle atteignaient 2026-12-26 19:00 UTC. Aucun événement de test synthétique n’a été injecté dans Kafka, Cassandra ou Iceberg.

## Collecte et droits OBIS

Les tables batch restent en cohérence avec l’acquisition validée : 538 039 occurrences source et 54 réponses brutes JSON, sans UUID dupliqué dans le manifeste d’acquisition. La table Silver exclut 29 jeux en attente de revue de citation/droits et conserve l’intégralité des bruts. Le rapport de revue corrigé distingue 27 « Citation absente », 1 « Droits/licence absents », et 1 « Citation et droits/licence absents ».

Sources de détail : [data_acquisition_report.md](data_acquisition_report.md), [data_quality_report.md](data_quality_report.md), [obis_dataset_review_required.csv](obis_dataset_review_required.csv), [obis_dataset_exclusions.md](obis_dataset_exclusions.md), `data/raw/obis/query.json` et les manifests sous `data/raw/`.

## Architecture et garanties de livraison

- Le producteur lit le fichier roulant NDBC 42001 et ne republie pas l’historique au premier démarrage. Chaque publication attend `acks=all` avant la mise à jour atomique du high-water mark.
- Le consommateur a l’auto-commit désactivé et commit l’offset exact après l’écriture Cassandra.
- Kafka-python n’expose pas l’option `enable_idempotence` du producteur Java. Les retries peuvent donc reproduire un enregistrement si une réponse réseau est ambiguë; clé stable, clé primaire Cassandra et MERGE Iceberg rendent les écritures aval idempotentes.
- Spark Structured Streaming écrit le raw dans `bronze.noaa_kafka_raw_stream`, les événements typés dans `silver.noaa_42001_stream_events`, puis fenêtres/alertes dans Gold. Les checkpoints persistants résident en HDFS sous `/warehouse/marinewatch/checkpoints/`.
- L’ancienne table `bronze.noaa_kafka_raw` (issue des premiers essais) est laissée intacte et hors du chemin canonique. Elle contient des messages NOAA réels. Les nouvelles écritures sont dans `noaa_kafka_raw_stream`.
- Le dashboard est en lecture seule vis-à-vis des tables batch; ses métriques exportées sont dans [batch_metrics.json](dashboard/batch_metrics.json) (201 018 octets). Les données de streaming du dashboard viennent des tables Cassandra dédiées.

## Docker Desktop et services

Le client Docker est présent sous `%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe`; Compose est 5.7.0, Engine 29.9.3. Le terminal ne résolvait pas `docker` car le chemin Docker Desktop n’était pas dans son `PATH`; appeler l’exécutable par chemin direct fonctionne. Le moteur Desktop et les services sont actifs. Aucun composant Docker n’a été réinstallé.

## Conformité et limites documentaires

Note de correction documentaire du 26 décembre 2026 : les consignes TP1 à TP4 ont depuis été fournies et examinées. Ce rapport technique, qui atteste l’état fonctionnel MarineWatch, ne constitue pas une validation complète des exercices officiels. Sqoop/PostgreSQL est demandé par le TP2 et demeure non implémenté; il ne faut pas considérer le PostgreSQL du Hive Metastore comme sa source. Les écarts sont détaillés dans [l’audit final](audit_final_conformite_marinewatch.md) et le [plan de correction](plan_correction_marinewatch.md).

## Fichiers de suivi

- [README.md](../README.md)
- [docs/streaming.md](../docs/streaming.md)
- [docs/anomaly_detection.md](../docs/anomaly_detection.md)
- [docs/dashboard.md](../docs/dashboard.md)
- [docs/testing.md](../docs/testing.md)
- [implementation_report.md](implementation_report.md)

## Mise à jour après l’audit académique — 26 décembre 2026, relevés 20:19–20:36 UTC

### Contrôles runtime exécutés

Les vérifications suivantes ont été lancées en lecture seule avec `docker.exe` par chemin complet. `docker` n’est pas résolu par le PATH de ce shell, mais le binaire documenté fonctionne.

| Contrôle | Résultat observé |
|---|---|
| Docker Desktop / Engine / Compose | Docker Desktop 4.99.0, Engine et CLI 29.9.3, Compose 5.7.0; contexte `desktop-linux`. |
| `docker compose -p marinewatch config --quiet` | Succès. |
| Conteneurs actuels | 17 conteneurs `marinewatch-*` actifs, dont HDFS, YARN, Hive, Spark, Kafka, Cassandra, producer, consumer, Structured Streaming, API et dashboard. |
| Anciens conteneurs | 17 conteneurs `marinewatch-codex-*` toujours présents à l’arrêt; pas supprimés. |
| Volumes/réseau | Les six volumes historiques exacts `marinewatch-codex_*` montent leurs volumes persistants existants; `marinewatch-net` est le réseau du projet. Aucun volume n’a été supprimé. |
| HDFS raw OBIS | 54 fichiers, 1 082 640 124 octets sous `/marinewatch/raw/obis/api_pages`. |
| Checkpoints HDFS | `/warehouse/marinewatch/checkpoints` présent : 427 répertoires, 3 296 fichiers, 170 491 octets au relevé de 20:33 UTC. Aucun checkpoint supprimé. |
| Hive batch | Silver OBIS 263 175; Gold espèces/année 5 055; NOAA horaire 43 798; NOAA annuel 5. |
| Kafka | Topic `noaa-42001-observations` consultable, une partition et RF1; Cluster ID `MkU3OEVBNTcwNTJENDM2Qk`. |
| Cassandra | `system.local` répond; cluster `marinewatch-codex`, version 4.1.12. |
| API/dashboard/Spark UI | API `/health` HTTP 200; `/api/summary` expose périmètre et volume acquis; `/api/noaa/live` disponible; dashboard et Spark UI HTTP 200. Au relevé de 20:19 UTC, dernière observation retournée : 19:40 UTC. |

### Correctif Structured Streaming

Le relevé initial du conteneur montrait 59 redémarrages et les logs donnaient `AnalysisException: TABLE_OR_VIEW_NOT_FOUND` pour la vue temporaire du `MERGE` dans `foreachBatch`. Le premier essai a isolé le nom de vue par table, mais l’erreur persistait; l’analyse du contexte PySpark a conduit à utiliser `frame.sparkSession` pour enregistrer et résoudre la vue dans la session du DataFrame.

Après contrôle de syntaxe Python, seul `structured-streaming` a été redémarré. Son checkpoint HDFS n’a pas été effacé. Les callbacks ont traité deux micro-batches de messages Kafka déjà disponibles. Au relevé de 20:19 UTC, les tables avaient 37 lignes Bronze pour 37 offsets distincts, 33 Silver pour 33 `event_id` distincts, 20 fenêtres et 3 alertes. À 20:33:51 UTC, le compteur Kafka indiquait offset suivant 38, le consumer Cassandra était à offset 38 avec lag 0, les tables avaient 38 Bronze / 38 offsets uniques, 38 Silver / 38 IDs uniques, 24 fenêtres et 3 alertes; Cassandra contenait 38 observations. À 20:36:12 UTC, le log-end offset et consumer offset étaient encore 38 et lag 0; Cassandra contenait toujours 38 observations. Comme la source n’a pas fourni de nouvel événement dans cette minute, l’offset ne progresse pas; la consommation est à jour. Le conteneur était actif depuis 20:17:27 (environ 19 minutes), avec `RestartCount=0`, dont la suite automatisée s’est exécutée. Le scan des logs post-correctif n’a trouvé aucune nouvelle exception. Aucun événement synthétique n’a été publié.

Le redémarrage et la surveillance de 19 minutes avec tests en parallèle confirment que le processus reste actif et que les offsets disponibles sont consommés sans doublon observé. Cela ne garantit pas une fraîcheur instantanée : l’API rendait la mesure de 19:40 UTC au contrôle de 20:19 UTC, et aucun nouvel offset n’est apparu dans la dernière minute. La source reste un fichier NDBC roulant interrogé par polling.

### Relevé prolongé final — 20:41–20:42 UTC

La surveillance a continué après les contrôles précédents. À 20:41:57 UTC, `marinewatch-structured-streaming-1` était toujours `running`, avait `RestartCount=0` depuis 20:17:27 UTC (environ 24 min 30 s), et ses logs depuis ce démarrage ne contenaient que des lignes `batch=...`, sans `ERROR`, `Exception` ou `Traceback`. Kafka avait progressé à l’offset suivant 40 et le groupe `marinewatch-cassandra-v1` était à 40, lag 0.

À 20:42:17 UTC, les tables indiquaient 40 lignes Bronze / 40 clés topic-partition-offset uniques, 40 lignes Silver / 40 IDs uniques, 25 fenêtres Gold et 3 alertes. Le checkpoint comptait 427 répertoires, 4 189 fichiers, 215 141 octets. Cassandra comptait 40 observations. Le topic a progressé de 38 à 40 après le premier relevé et la table Bronze/Silver a suivi sans doublon observé.

Le producteur avait fait un poll réussi à 20:39:16 UTC avec highwater `2026-12-26T20:10`; son dernier envoi de donnée était l’observation de 20:10 UTC. Cela indique une source NDBC en retard d’environ 32 minutes à cet instant. Le processus et son lag Kafka sont sains, mais la fraîcheur métier dépend de la publication NDBC; aucune donnée ne doit être inventée pour masquer ce délai.

### Livrables créés ou actualisés

- `audit_final_conformite_marinewatch.md` : statut par exigence cahier des charges et TP1–TP4, preuves runtime actuelles et limites académiques.
- `plan_correction_marinewatch.md` : P0–P3 et risques de modifications TP/Kafka.
- `rapport_academique_marinewatch.md` et `rapport_academique_marinewatch.pdf` : rapport source et PDF de travail de trois pages; rendu des pages contrôlé. Des captures runtime datées restent à intégrer.
- `demo_soutenance_marinewatch.md` : déroulé, commandes de lecture, Q/R et checklist de captures.
- `jobs/streaming/noaa_structured_streaming.py` : correction de session de vue temporaire par table, validée par micro-batches observés.
- `docs/streaming.md`, `docs/testing.md`, `reports/demo_soutenance_marinewatch.md` : anciennes mesures marquées historiques et résultats/limites post-correctif ajoutés.

### Suite automatisée

`scripts/test_project.ps1` a été exécuté après le correctif. Résultats : Compose config réussi; tests Kafka **6/6**; tests Spark d’anomalies **4/4 types** sur données de test en mémoire; contrôles API, Kafka, Cassandra, dashboard; requêtes Hive batch **263 175 / 5 055 / 43 798**; script terminé avec `PASS`. Ce script ne teste pas spécifiquement le `MERGE` de streaming; la preuve complémentaire est le traitement observé de micro-batches réels et les comptes uniques.

### Diff / périmètre des modifications

Le dossier ne contient pas de dépôt Git exploitable (`git status` indique que le répertoire n’est pas un dépôt), donc aucun diff versionné avec HEAD n’est disponible. Le contrôle a porté sur les fichiers modifiés pendant cette tâche : `README.md`, les rapports d’audit/plan/validation/implémentation/démonstration/rapport académique, `docs/streaming.md`, `docs/testing.md`, `jobs/streaming/noaa_structured_streaming.py`, le script de rendu du PDF et le PDF généré. Le code applicatif modifié se limite à `merge_batch`: source view unique par cible et `session = frame.sparkSession`, puis `session.sql(...)`. Compose, les six volumes, le Cluster ID Kafka, le cluster Cassandra, checkpoints, autres projets et données scientifiques n’ont pas été modifiés.

### Résultat final

Le socle est resté actif environ 25 minutes, dont l’exécution de la suite automatisée; RestartCount reste à zéro et les logs post-correctif sont sans exception. Le topic a progressé jusqu’à l’offset 40, le consumer est à jour, et 40 clés uniques figurent dans Bronze/Silver; les checkpoints et Cassandra persistent. Le seuil brut de 100 Mo est dépassé. Le projet **reste incomplet académiquement** : exercices prescrits TP1–TP3 absents, Kafka mono-broker, démo non répétée et captures runtime à intégrer dans le PDF. Le polling du fichier NDBC avait environ 32 minutes de retard sur sa dernière observation. Aucun périmètre scientifique n’a été modifié et aucun ancien conteneur, volume, image ou fichier brut n’a été supprimé.

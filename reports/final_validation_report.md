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

Note de correction documentaire du 26 décembre 2026 : les consignes TP1 à TP4 ont depuis été fournies et examinées. Ce rapport technique ne constitue pas une validation complète de tous les exercices officiels. Le dernier test isolé a depuis réussi l’import Sqoop/PostgreSQL de métadonnées; les exercices TP absents restent des écarts académiques et ne sont pas couverts par ce résultat.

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

- `rapport_academique_marinewatch.md` et `rapport_academique_marinewatch.pdf` : rapport source et PDF de travail de trois pages; rendu des pages contrôlé. Des captures runtime datées restent à intégrer.
- `demo_soutenance_marinewatch.md` : déroulé, commandes de lecture, Q/R et checklist de captures.
- `jobs/streaming/noaa_structured_streaming.py` : correction de session de vue temporaire par table, validée par micro-batches observés.
- `docs/streaming.md`, `docs/testing.md`, `reports/demo_soutenance_marinewatch.md` : anciennes mesures marquées historiques et résultats/limites post-correctif ajoutés.

### Suite automatisée

`scripts/test_project.ps1` a été exécuté après le correctif. Résultats : Compose config réussi; tests Kafka **6/6**; tests Spark d’anomalies **4/4 types** sur données de test en mémoire; contrôles API, Kafka, Cassandra, dashboard; requêtes Hive batch **263 175 / 5 055 / 43 798**; script terminé avec `PASS`. Ce script ne teste pas spécifiquement le `MERGE` de streaming; la preuve complémentaire est le traitement observé de micro-batches réels et les comptes uniques.

### Diff / périmètre des modifications

Le dossier ne contient pas de dépôt Git exploitable (`git status` indique que le répertoire n’est pas un dépôt), donc aucun diff versionné avec HEAD n’est disponible. Le contrôle a porté sur les fichiers modifiés pendant cette tâche : `README.md`, les rapports de validation/implémentation/démonstration/rapport académique, `docs/streaming.md`, `docs/testing.md`, `jobs/streaming/noaa_structured_streaming.py` et le script de rendu du PDF. Le code applicatif modifié se limite à `merge_batch`: source view unique par cible et `session = frame.sparkSession`, puis `session.sql(...)`. Compose, les six volumes, le Cluster ID Kafka, le cluster Cassandra, checkpoints, autres projets et données scientifiques n’ont pas été modifiés.

### Résultat final

Le socle est resté actif environ 25 minutes, dont l’exécution de la suite automatisée; RestartCount reste à zéro et les logs post-correctif sont sans exception. Le topic a progressé jusqu’à l’offset 40, le consumer est à jour, et 40 clés uniques figurent dans Bronze/Silver; les checkpoints et Cassandra persistent. Le seuil brut de 100 Mo est dépassé. Le projet **reste incomplet académiquement** : exercices prescrits TP1–TP3 absents, Kafka mono-broker, démo non répétée et captures runtime à intégrer dans le PDF. Le polling du fichier NDBC avait environ 32 minutes de retard sur sa dernière observation. Aucun périmètre scientifique n’a été modifié et aucun ancien conteneur, volume, image ou fichier brut n’a été supprimé.

## Mise à jour de finalisation — 26 décembre 2026

**Travail effectué dans cette session :** correction/simplification de l’expression Gold OBIS fautive dans `jobs/spark_batch.py`; lecture des fichiers locaux convertie en URI `file://` via `Path.as_uri()`; aucun `removeprefix`/`removesuffix` restant; paramétrage Spark adaptatif et taille de partition d’entrée réduite. Le chemin batch conserve les fichiers bruts en Bronze et écrit les transformations Silver/Gold de façon additive. Une voie Sqoop isolée a été ajoutée : base PostgreSQL dédiée, import HDFS, table Bronze Iceberg et indicateur Gold de couverture des métadonnées. Le test à froid inclut ce profil, le simulateur isolé, la vérification Time Travel et la reprise des flux.

**Contrôles exécutés ici :** analyseur PowerShell sur les scripts (`PASS`); `node --check` du convertisseur de rapport (`PASS`); génération du Compose froid effectuée. La commande `scripts/run_cold_start_test.ps1` s’arrête avant toute action Docker car l’accès à `%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe` est refusé par Windows. Le test n’a donc créé ni conteneur ni volume et n’a pas écrit dans le projet historique. `py -3` ne trouve pas d’interpréteur Python installé; les jobs Python et la configuration YAML n’ont pas été exécutés.

**Livrables bloqués :** tentative d’export PDF via Word COM également refusée (`E_ACCESSDENIED`); le PDF existant est antérieur aux modifications Markdown et doit être régénéré. Le ZIP de travail contient donc le rapport Markdown et une note `PDF_PENDING.md`, pas le PDF demandé. La voie Sqoop dépend d’un téléchargement d’image et de dépendances réseau lors du build et demeure non validée. Les erreurs de syntaxe et d’intégration potentielles ne peuvent pas être exclues sans un environnement Python/Docker accessible.

**Nettoyage final au 27 décembre :** après le `PASS` coldstart fourni, les dossiers/livrables de laboratoire et d’audit interne seront retirés après vérification de leurs références; les données brutes et les répertoires Docker isolés restent protégés. Les anciens ZIP seront remplacés par une seule archive de remise. Aucun volume, conteneur, image ou fichier brut ne sera supprimé.

## Résultat d’intégration transmis — 27 décembre 2026

L’extrait de console transmis par l’utilisateur confirme que le Compose `marinewatch-coldstart` a passé `config`, que les services ont démarré et que l’API a atteint son étape de préparation. L’export compact a produit 109 lignes; PostgreSQL a confirmé `COPY 109`. Sqoop 1.4.7 a généré `obis_dataset_metadata.jar`, mais l’unique tâche MapReduce locale a échoué avant tout transfert vers HDFS avec `ClassNotFoundException: Class obis_dataset_metadata not found` (0 octet, 0 enregistrement transféré). Le batch Bronze/Silver/Gold suivant n’a donc pas été exécuté.

Le journal contient aussi la suppression manuelle du chemin d’échec sous le HDFS **coldstart** et un `TRUNCATE` dans le PostgreSQL **coldstart**, avant cet essai. Ces opérations rapportées ne concernent pas les volumes historiques MarineWatch. Après l’erreur, la table PostgreSQL a été rechargée par `COPY 109`; elle contient donc les lignes du manifeste et le chemin d’import a pu être partiellement créé.

Correctif local non rejoué : `HADOOP_CLASSPATH=/opt/sqoop/lib/*` dans le service Sqoop et l’appel; le chemin HDFS est désormais unique à chaque essai et PostgreSQL utilise un upsert idempotent. Le test régénère le Compose froid depuis le fichier source avant son exécution. Le prochain essai peut repartir sans supprimer les sorties précédentes. Docker CLI reste inaccessible à l’agent dans sa session; aucun résultat après ce correctif n’est revendiqué.

## Second Sqoop attempt — 27 December 2026

The log supplied for the next cold-start attempt shows that the earlier class-loading failure was replaced by a code-generation error: generated Java contains the invalid escape `"\N"` and `javac` reports 12 `illegal escape character` errors. Sqoop stopped before launching the MapReduce import; no HDFS records were transferred. The cause was reducing the shell argument from the two backslashes required by Sqoop’s Java code generator to one. The script now passes the escaped null marker with two backslashes again. This correction is not yet run. The unique HDFS output path and PostgreSQL upsert allow a retry without deleting old cold-start rows or output paths.

## Troisième essai — Sqoop/Bronze réussi, batch en cours dans la capture

Le journal transmis le 27 décembre confirme `PASS: isolated Sqoop metadata import reached .../sqoop/obis_dataset_metadata and Iceberg Bronze; rows=109`. Le test a ensuite franchi le premier batch et commencé la relance idempotence (`6/8`). La capture s’arrête 41 secondes après le lancement du second Spark batch; elle ne contient ni son code retour ni le verdict final du script. Le test complet reste donc en cours/non confirmé à ce relevé.

## Validation cold-start confirmée — 27 décembre 2026

La nouvelle sortie PowerShell fournie après l’essai complet confirme la fin de `scripts/run_cold_start_test.ps1 -LeaveRunning` avec le verdict final : `PASS: cold-start batch, Cassandra serving, marked simulator, Iceberg snapshots, and checkpoint-preserving restart completed.` Cette preuve remplace le statut « en cours/non confirmé » de l’addendum précédent.

Mesures et assertions visibles dans cette exécution isolée :

| Contrôle | Résultat observé |
|---|---|
| Sqoop / OBIS metadata | 109 lignes importées dans HDFS puis Bronze Iceberg; message `PASS` explicite |
| Bronze OBIS | 54 pages; 54 empreintes distinctes |
| Bronze NOAA historique | 5 archives; 5 empreintes distinctes |
| Silver OBIS | 263 175 lignes; 263 175 `obs_id` distincts |
| Silver NOAA 42001 | 43 798 lignes; 43 798 identifiants d’observation distincts |
| Rejets NOAA | 2 lignes |
| Silver simulé | 98 événements distincts avant le contrôle après redémarrage; aucun non marqué |
| Silver simulé après reprise | 372 événements distincts; aucun non marqué |
| Iceberg Time Travel | lecture seule réussie; deux snapshots de `263175` lignes, IDs `6456509740945658239` et `3897446590713214102` |
| Services | Compose affiche les services isolés et le test termine par `PASS` |

Le test a exécuté le même batch deux fois et a relu les tables pour contrôler les clés distinctes. Il a vérifié la présence des deux répertoires de checkpoint HDFS après le redémarrage de Structured Streaming; il n’a supprimé aucun volume. Le test a aussi obtenu le résumé batch par l’API/Cassandra, vérifié l’HTTP 200 du dashboard, puis observé les fenêtres et alertes simulées par l’API. Aucune capture d’écran n’a été jointe à la sortie.

Limites à conserver dans l’interprétation : le script affiche `1/8` à `7/8`, puis `8/9` et `9/9`; sa numérotation est incohérente, même si le verdict final est explicite. Les noms des volumes sont séparés sous `marinewatch-coldstart_*`, mais l’extrait montre que les conteneurs existaient déjà depuis environ une heure. Il ne prouve donc pas qu’ils étaient vierges lors de cette dernière exécution, ni un tout premier démarrage sur des volumes neufs. Le résultat établit un démarrage/essai isolé et les contrôles applicatifs ci-dessus; il ne démontre pas une répétition depuis stockage initial vide. Comme `-LeaveRunning` était fourni, les services coldstart restent démarrés à la fin de la sortie. Aucun Docker CLI n’a été exécuté par l’agent dans cette session; ces mesures proviennent uniquement de la sortie fournie par l’utilisateur.

## Préparation de l’archive après validation coldstart — 27 décembre 2026

La sortie fournie par l’utilisateur pour `scripts/run_cold_start_test.ps1 -LeaveRunning` se termine par PASS. Les mesures consignées dans le rapport académique et le rapport d’implémentation incluent Sqoop 109 lignes, Silver OBIS 263 175 lignes/IDs distincts, Silver NOAA 43 798 lignes/IDs distincts et 2 rejets, simulation marquée 372 événements distincts après reprise, et deux lectures Iceberg Time Travel de 263 175 lignes chacune. La sortie ne prouve pas que les volumes étaient vides au début; elle indique que les services coldstart sont restés démarrés.

L’archive `dist/MarineWatch_submission_20261227_coldstart.zip` a été créée et relue : 69 entrées, 128 266 octets, zéro entrée interdite. Elle inclut `preflight/OBIS_pilot_query.json`, l’échantillon OBIS, les scripts et le rapport académique Markdown. Elle n’inclut pas le PDF, car le fichier PDF du workspace est antérieur aux modifications Markdown et le nouvel export n’a pas abouti; `reports/PDF_PENDING.md` est présent dans l’archive pour le signaler.

Les anciens ZIP de `dist/` ont été retirés après vérification de cette nouvelle archive. Le fichier HTML temporaire créé pour l’aperçu PDF a été retiré; aucun dossier d’état, checkpoint, volume Docker, fichier brut, table ou donnée de service n’a été supprimé. Les dossiers d’audit ciblés et `tp-labs/` avaient déjà été retirés après vérification de la sauvegarde. La sauvegarde hors projet reste présente avec 152 fichiers pour 1 085 808 954 octets.

La livraison demeure incomplète tant que le PDF à jour n’est pas généré et contrôlé. Les données coldstart et les contrôles ci-dessus sont rapportés depuis la sortie fournie par l’utilisateur; aucun nouveau contrôle Docker n’a été réalisé par l’agent.

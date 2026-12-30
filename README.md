# MarineWatch

Projet Big Data éducatif sur la biodiversité et l’environnement marin du golfe du Mexique. Le périmètre acquis est fixe : OBIS 2000–2004 dans le polygone marin documenté, puis les archives NDBC de la bouée 42001. Architecture : Lakehouse avec Spark/Iceberg pour le batch, et Lambda Kafka/Cassandra pour les nouveaux relevés de la source NDBC roulante.

## Dernier état mesuré (historique, 26-12-2026 20:42 UTC)

538 039 occurrences OBIS, 54 réponses API intactes et sans UUID dupliqué; cinq archives NOAA couvrant 43 798 lignes horaires; instantané NOAA temps réel conservé séparément. Le volume réellement stocké est 1 084 128 465 octets. Le détail est dans [le rapport d’acquisition](reports/data_acquisition_report.md) et [le rapport de qualité](reports/data_quality_report.md). Vingt-neuf datasets OBIS dont les droits ou citations manquent sont recensés dans `reports/obis_dataset_review_required.csv`; ils sont exclus des tables Silver/Gold jusqu’à revue.

## Acquisition depuis un dossier vide

Après installation de Docker Desktop, démarrer le moteur Linux puis ouvrir PowerShell à la racine. Les scripts téléchargent les cinq années de NOAA et la période OBIS configurée dans le manifeste; ils écrivent les bruts sous `data/raw/` et les conservent :

```powershell
.\scripts\acquire_obis.ps1
.\scripts\acquire_noaa_archives.ps1
.\scripts\validate_acquisition.ps1
```

L’acquisition OBIS complète peut dépasser 100 Mo et demande une connexion réseau. Les fichiers bruts volumineux sont volontairement absents du ZIP. Après validation des fichiers, suivre le démarrage Docker ci-dessous.

## Démarrage

Pré-requis : Docker Desktop avec moteur Linux actif, au moins 8 Go libres pour les services du projet, Python 3.10+ pour les scripts locaux. Ne pas lancer `docker compose down -v`, `docker volume prune`, ni `docker system prune`; les volumes Docker sont persistants.

Le CLI peut ne pas être dans le PATH du terminal. Dans PowerShell, le chemin trouvé lors du diagnostic est :

```powershell
$docker = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
& $docker version
```

À la racine du projet, valider puis démarrer le socle. La configuration des six volumes garde leurs noms physiques historiques et Compose n’utilise plus `external: true`; ne lancez `up` qu’après une validation `config` réussie et inspection des volumes existants :

```powershell
& $docker compose -p marinewatch config
& $docker compose -p marinewatch up -d --build
& $docker compose -p marinewatch ps
```

Interfaces prévues : HDFS NameNode `http://localhost:19870`, Spark `http://localhost:18080`, API `http://localhost:18001/docs`, tableau Streamlit `http://localhost:18501`, Kafka `localhost:19092`, Cassandra `localhost:19042`. Le projet Compose s’appelle `marinewatch` et son réseau `marinewatch-net`. Pour protéger les données, les six volumes existants conservent explicitement leurs noms physiques `marinewatch-codex_*`.

## Batch et Lakehouse

Le socle lance HDFS, Spark, Kafka, Cassandra, l’API et le tableau de bord. YARN/MapReduce et Hive s’activent séparément, car le poste héberge déjà d’autres stacks Docker :

```powershell
& $docker compose -p marinewatch --profile mapreduce up -d
& $docker compose -p marinewatch --profile batch up -d
.\scripts\submit_mapreduce.ps1
.\scripts\submit_spark_batch.ps1
```

Le job Spark écrit les octets originaux OBIS et les gzip NOAA dans `mw.bronze.obis_raw_pages` et `mw.bronze.noaa_raw_archives`, puis écrit des tables additives `*_curated` Silver/Gold avec clés de merge idempotentes et motifs de rejet. Il n’utilise pas `createOrReplace` sur les anciennes tables. Les jeux OBIS sans droits/citations restent exclus de Silver et sont tracés dans `mw.silver.obis_rejected_rows`. Les résultats résumés sont envoyés vers Cassandra; le dashboard lit ces résultats via l’API. Cette nouvelle voie doit être validée sur le Compose de démarrage à froid avant exécution contre les volumes historiques.

Le job Hadoop Streaming calcule un nombre d’occurrences par année et nom scientifique. Les résultats vont dans HDFS (`/marinewatch/results/obis_species_year`). La copie de pages dans HDFS est une copie de travail; les sources originales restent dans `data/raw`.

Le dashboard ne dépend plus de `reports/dashboard/batch_metrics.json`. `scripts/export_dashboard_metrics.ps1` est un ancien outil conservé pour traçabilité; ne pas l’utiliser pour alimenter la nouvelle vue.

## Lambda temps réel

Après démarrage du socle, lancer explicitement les deux services :

```powershell
& $docker compose -p marinewatch --profile streaming up -d --build noaa-producer noaa-consumer
```

Le producteur sonde le fichier NDBC officiel toutes les cinq minutes. Au premier démarrage, il enregistre le dernier horodatage disponible sans publier les lignes existantes; il ne publie ensuite que les horodatages plus récents. Le consommateur stocke les messages dans Cassandra avec clé station/horodatage. Cette source est un fichier texte roulant, pas une API push. Les données historiques ne sont jamais injectées dans Kafka comme si elles étaient live.

Le traitement Spark Structured Streaming se lance avec les deux composants Python et le profil streaming :

```powershell
.\scripts\start_streaming.ps1
```

Spark consomme le topic Kafka avec trois checkpoints persistants sous `hdfs://namenode:9000/warehouse/marinewatch/checkpoints/` : journal Bronze brut, événements Silver dédupliqués et fenêtres Gold. Les checkpoints résident dans le volume HDFS persistant. Les fenêtres terminées et les alertes sont écrites dans Iceberg; l’API les transmet à Cassandra avec des clés idempotentes. La lecture Kafka de Spark a son propre suivi d’offset par checkpoint; elle ne dépend pas du groupe Python vers Cassandra.

Le tableau de bord Streamlit se réexécute toutes les 10 secondes. Les résultats batch sont lus depuis Cassandra par `/api/dashboard/analytics`; les mesures réelles restent dans le keyspace réel. Pour le parcours de démonstration isolé, activez explicitement le profil `simulation` : le producteur écrit uniquement dans `noaa-42001-simulated`, le consommateur stocke uniquement sous `marinewatch_simulation.noaa_events`, et l’API/dashboard les étiquettent simulation. N’activez pas ce profil dans un test de validation des données scientifiques.

```powershell
& $docker compose -p marinewatch --profile simulation up -d --build noaa-simulator noaa-simulation-consumer simulated-structured-streaming
Invoke-RestMethod http://localhost:18001/api/noaa/simulation
Invoke-RestMethod http://localhost:18001/api/noaa/simulation/windows
Invoke-RestMethod http://localhost:18001/api/noaa/simulation/alerts
```

## Snapshots Iceberg et test à froid

Le contrôle snapshots/Time Travel est en lecture seule et vise seulement la table additive curated :

```powershell
.\scripts\verify_iceberg_timetravel.ps1
```

Pour le démarrage à froid, générer un Compose séparé : il emploie ses six volumes neufs, son réseau, son Cluster ID Kafka et des ports hôtes décalés. Il ne réutilise aucun volume de la plateforme persistante.

```powershell
.\scripts\new_cold_start_compose.ps1
.\scripts\run_cold_start_test.ps1
```

Le test `scripts/run_cold_start_test.ps1` démarre le projet isolé, mais n’a pas été exécuté dans l’environnement où le CLI Docker est inaccessible. Ne faites pas de `down -v` ou de prune; les volumes de test sont également conservés.

Pour les contrôles unitaires et les vérifications de services :

```powershell
.\scripts\test_project.ps1
```

Arrêt sans suppression des volumes :

```powershell
& $docker compose -p marinewatch stop
```

## Stockage et nettoyage

| Catégorie | Mesure / estimation initiale |
|---|---:|
| Sources brutes conservées | 1,084 Go mesurés |
| Copie HDFS des pages OBIS | environ 1,08 Go supplémentaire, réplication 1 |
| Iceberg batch HDFS, `warehouse/` | 73 380 780 octets mesurés lors de la validation |
| Checkpoints Structured Streaming | persistants dans HDFS sous `/warehouse/marinewatch/checkpoints/`; leur taille croît avec les offsets et l’état watermark |
| Kafka checkpoints/journaux | généralement <0,5 Go pour ce débit et cette rétention locale |
| Cassandra streaming | généralement <0,5 Go pour un usage de démonstration |
| Espace de travail libre conseillé | 5–8 Go en plus des données brutes |

Les estimations non mesurées sont des enveloppes de planification, pas des mesures. Garder les gzip NOAA et JSON OBIS originaux. Les fichiers temporaires de préparation peuvent être supprimés après réussite; ne supprimer aucun volume Docker pour libérer de la place. Pour réviser les coûts, mesurer `docker system df` et les répertoires `warehouse/` et `tmp/`, puis nettoyer seulement les fichiers explicitement temporaires du projet.

## Vérifications

```powershell
.\scripts\acquire_obis.ps1
.\scripts\acquire_noaa_archives.ps1
.\scripts\validate_acquisition.ps1
.\scripts\test_project.ps1
.\scripts\verify_iceberg_timetravel.ps1
& $docker compose -p marinewatch logs --tail 100 namenode datanode spark-master spark-worker kafka cassandra api dashboard
Invoke-RestMethod http://localhost:18001/health
Invoke-RestMethod http://localhost:18001/api/summary
```

Sources principales : [OBIS API](https://api.obis.org/v3/occurrence), [manuel OBIS et citations](https://manual.obis.org/citing), [archives NDBC](https://www.ndbc.noaa.gov/data/historical/stdmet/), [fichier temps réel 42001](https://www.ndbc.noaa.gov/data/realtime2/42001.txt), [définitions des mesures NDBC](https://www.ndbc.noaa.gov/faq/measdes.shtml).

## Préparation de remise

`scripts/package_clean_zip.ps1` construit une archive de remise sans `backup/`, `tp-labs/`, `data/raw/`, `state/`, `tmp/`, `warehouse/`, caches, ni rapports d’audit internes. L’archive coldstart actuellement vérifiée est `dist/MarineWatch_submission_20261227_coldstart.zip` (69 entrées, aucune entrée interdite). Elle contient le rapport académique Markdown et `reports/PDF_PENDING.md`; le PDF final reste à régénérer avant la remise.

## Dossier académique

- Rapport académique source : [reports/rapport_academique_marinewatch.md](reports/rapport_academique_marinewatch.md). La preuve coldstart du 27 décembre est consignée dans le Markdown; le PDF doit être régénéré avant remise pour inclure cette mise à jour.
- Déroulé de démonstration et questions de soutenance : [reports/demo_soutenance_marinewatch.md](reports/demo_soutenance_marinewatch.md).



## Import Sqoop isolé

Le profil `sqoop` ajoute un PostgreSQL séparé pour les métadonnées OBIS et un client Sqoop. Il est inclus dans le test à froid, qui importe dans une base, un répertoire HDFS et une table Iceberg neufs. Ne l’activez pas sur le projet persistant avant validation du test isolé :

Le test froid appelle automatiquement `scripts/run_sqoop_metadata_import.ps1` après le démarrage des services isolés.

La table `mw.bronze.obis_dataset_metadata` alimente `mw.gold.obis_metadata_quality_curated`. Les chaînes de connexion et mots de passe fournis dans Compose sont des valeurs locales de démonstration, à remplacer par des secrets hors dépôt pour un déploiement réel.


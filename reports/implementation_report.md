# Rapport final d’implémentation — MarineWatch

## Addendum : évolutions CDC en attente de validation runtime (26-12-2026 22:02 UTC)

Les modifications suivantes sont présentes dans le workspace, mais ne sont pas déployées :

1. Compose conserve les six noms physiques de volumes et retire uniquement `external: true`. `docker compose config` n’a pas pu être exécuté.
2. Le batch Spark écrit les octets originaux des pages OBIS et les gzip NOAA dans de nouvelles tables Bronze Iceberg; Silver applique les règles de période, polygone maritime, coordonnées, licences/citations et déduplication, avec tables de rejet par motif; Gold agrège occurrences par espèce/année et NOAA par année, avec qualité WTMP.
3. Le job envoie un résumé JSON directement vers l’API; l’API persiste le payload en Cassandra et le dashboard le lit via `/api/dashboard/analytics`. L’ancien export manuel JSON est conservé mais n’est plus appelé par le dashboard.
4. Le profil Compose `simulation` produit vers un topic séparé et le consommateur persiste sous un keyspace Cassandra distinct; API et dashboard affichent ces événements sous l’étiquette simulation.
5. Un script génère un Compose de démarrage à froid avec six volumes indépendants, réseau, Cluster ID, ports et bind mounts de `state`/`tmp`/`warehouse` séparés; un orchestrateur ajoute les vérifications de qualité, snapshots et Time Travel.

Le nouveau traitement est additif et utilise des noms `*_curated`; il ne remplace pas les tables Iceberg historiques. Le Silver OBIS lit le contenu JSON depuis Bronze Iceberg; le Silver NOAA décompresse depuis les octets gzip de Bronze, puis contrôle les timestamps et les doublons. Aucune commande Spark ou migration de table n’a été exécutée. En particulier, la compatibilité des schémas, le test du point-dans-polygone, l’écriture binaire Iceberg, l’API Cassandra, la syntaxe de Compose et le comportement Streamlit restent à valider sur le projet de test. Aucun résultat chiffré nouveau n’est revendiqué.

État observé le 26 décembre 2026. Le périmètre est resté celui validé : Golfe du Mexique, OBIS 2000–2004, station NDBC 42001, architecture Lakehouse + Lambda.

## Acquisition brute

| Source | Données | Octets mesurés |
|---|---|---:|
| OBIS | 538 039 occurrences, 54 corps de réponses JSON intacts | 1 082 640 124 |
| NOAA/NDBC | Archives gzip 2000–2004, 43 798 lignes | 875 273 |
| NOAA/NDBC temps réel | Instantané texte 42001 | 613 068 |
| **Total brut** |  | **1 084 128 465** |

Le seuil de 100 Mo est dépassé par des données réelles. Les pages OBIS ont 538 039 UUID uniques et aucun doublon détecté. La requête emploie le polygone marin GCOOS documenté dans le rapport d’acquisition, simplifié à 0,05° pour satisfaire la limite de requête; le filtre OBIS `exclude=ON_LAND` a été appliqué et aucun résultat ne porte le drapeau `ON_LAND`.

Les détails de provenance, les tailles et les contrôles sont dans [le rapport d’acquisition](data_acquisition_report.md), [le rapport de qualité](data_quality_report.md), les manifestes `data/raw/obis/manifest.csv` et `data/raw/noaa/manifest.csv`, ainsi que `data/raw/obis/query.json`. Les 29 datasets OBIS sans droits ou citations suffisamment renseignés sont listés dans [le fichier de revue](obis_dataset_review_required.csv); ils restent dans les bruts et sont exclus des tables Silver/Gold en attendant revue.

## Traitements réalisés

### Lakehouse Spark + Iceberg + Hive

Le job Spark a écrit des tables Iceberg consultables par Hive :

| Table | Lignes observées |
|---|---:|
| `mw.silver.obis_occurrences` | 263 175 |
| `mw.gold.obis_species_year` | 5 055 |
| `mw.silver.noaa_42001_hourly` | 43 798 |
| `mw.gold.noaa_42001_yearly` | 5 |

La table OBIS Silver omet les occurrences associées aux 29 datasets nécessitant une revue des droits/citations. Les fichiers bruts complets restent disponibles. Pour NOAA, WTMP manque sur 197 des 43 798 lignes historiques. Les moyennes annuelles WTMP calculées en °C sont : 2000 26,3459; 2001 26,7245; 2002 26,8132; 2003 26,0571; 2004 26,2057.

### Hadoop Streaming / MapReduce

Le job final `job_1798293636109_0004` a réussi sur les 54 pages HDFS :

- entrées mapper : 54 fichiers;
- sorties mapper et entrées reducer : 538 039 occurrences;
- groupes année/nom scientifique et sorties reducer : 9 782;
- sortie HDFS : `/marinewatch/results/obis_species_year_20261226142008`;
- taille écrite annoncée par Hadoop : 244 860 octets.

Un essai antérieur avait un partitionnement de clé incorrect; il est conservé comme trace de diagnostic dans un chemin HDFS daté et n’est pas le résultat final. Le job final configure les champs année + nom scientifique comme clé composée.

## Flux Lambda et Structured Streaming

Le producteur Kafka sonde le fichier officiel NDBC 42001 à intervalle régulier. Au démarrage il enregistre le dernier horodatage source comme watermark et n’envoie pas l’historique déjà présent. Il attend l’accusé `acks=all` avant d’avancer le high-water mark. Le consommateur désactive l’auto-commit, persiste dans Cassandra avant commit explicite de l’offset et retente le même message en cas d’échec. Kafka-python n’expose pas l’option d’idempotence du producteur Java; les clés stables, clés Cassandra et MERGE Iceberg rendent les écritures aval idempotentes.

Le job Spark Structured Streaming est actif sur `noaa-42001-observations`, utilise des checkpoints HDFS sous `/warehouse/marinewatch/checkpoints/` et alimente Iceberg Bronze/Silver/Gold, puis Cassandra pour les vues API/dashboard. Mesures après redémarrage avec checkpoints conservés : Bronze 33 messages / 33 coordonnées Kafka uniques; Silver 32 événements / 32 identifiants uniques; 20 fenêtres Gold; 3 alertes Gold. Les 3 alertes sont deux écarts statistiques WTMP et une valeur WTMP manquante, calculés sur les observations réellement reçues. Le test Spark d’anomalies utilise des lignes explicitement `TEST-*` en mémoire seulement; aucun message synthétique n’a été publié dans les services.

L’instantané NDBC est un fichier texte à colonnes séparées par espaces et sentinelles `MM`, compatible avec un producteur de polling/déduplication Kafka; ce n’est pas une connexion push. Les observations live au test se sont avancées jusqu’à 2026-12-26 19:00 UTC.

## Services et contrôles

- API : `GET /health` renvoie HTTP 200; `GET /api/summary` renvoie les comptes acquis, le périmètre et les contrôles de qualité.
- Tableau Streamlit : HTTP 200.
- Docker Engine/client : 29.9.3; Docker Compose : 5.7.0; contexte Linux Docker Desktop actif lors du préflight.
- `docker.exe` est installé mais le terminal sandboxé courant ne peut pas résoudre le chemin sans accès étendu. Le chemin précédemment vérifié est `%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe`. Compose fonctionne via ce chemin quand l’accès au moteur Docker est autorisé. Aucun Docker n’a été réinstallé.
- Le ResourceManager était signalé `unhealthy` par un contrôle qui testait `localhost:8088`, alors que Hadoop écoute sur l’adresse réseau du service. Le contrôle Compose a été corrigé pour interroger `resourcemanager:8088`; seul ce conteneur MarineWatch a été recréé après la fin du job. Les conteneurs, images et volumes des anciens projets n’ont pas été touchés.
- Suite `scripts/test_project.ps1` réussie : configuration Compose; 6 tests unitaires Kafka; tests Spark de 4 types d’anomalie; contrôles API/Kafka/Cassandra/dashboard; comptes Hive batch 263 175 / 5 055 / 43 798. Les requêtes Hive read-only ont aussi confirmé les comptes streaming ci-dessus.

## Livrables de finalisation

Le contrôle détaillé des 29 jeux OBIS à revue requise est dans `obis_dataset_review_required.csv`; les raisons sont désormais lisibles (27 citations absentes, 1 droits/licence absents, 1 citation et droits/licence absents), et leur liste/source est dans `obis_dataset_exclusions.md`. Les bruts restent intacts et sont exclus des tables batch jusqu’à revue. Le dashboard lit le manifeste métrique batch et les tables de service Cassandra; l’export JSON fait 201 018 octets.

Note de correction documentaire du 26 décembre 2026 : les consignes TP1 à TP4 ont été fournies pour l’audit académique. Le projet existant ne contient pas tous leurs exercices; en particulier Sqoop/PostgreSQL du TP2 est une exigence académique distincte. L’import de métadonnées a depuis été exécuté avec succès dans le projet isolé, mais les autres exercices TP absents ne sont pas couverts par ce résultat. Les résultats MarineWatch consignés ci-dessus restent des preuves de traitements du domaine, et ne remplacent pas automatiquement chaque exercice TP.

## Stockage

Mesures HDFS après traitement :

| Emplacement | Taille logique observée |
|---|---:|
| `/marinewatch/raw/obis/api_pages` | 1 082 646 496 octets |
| `/warehouse` Iceberg | 73 380 780 octets |
| Sortie MapReduce finale | 244 860 octets écrits par Hadoop |

Les bruts locaux OBIS et NOAA totalisent 1 084 128 465 octets. Les journaux Kafka/checkpoints et la base Cassandra n’ont pas atteint de volume mesurable significatif pendant cette exécution; leur empreinte évoluera avec les événements et la rétention. Garder les fichiers sources et leurs manifestes. Les seuls éléments temporaires à nettoyer ultérieurement sont les fichiers explicitement temporaires du projet; aucun volume Docker n’est à supprimer.

## Sources officielles

- [API OBIS occurrences](https://api.obis.org/v3/occurrence)
- [Guide OBIS sur les citations](https://manual.obis.org/citing)
- [Métadonnées et accès OBIS](https://manual.obis.org/access)
- [Archives NDBC standard met](https://www.ndbc.noaa.gov/data/historical/stdmet/)
- [Fichier temps réel NDBC 42001](https://www.ndbc.noaa.gov/data/realtime2/42001.txt)
- [Définitions des mesures NDBC](https://www.ndbc.noaa.gov/faq/measdes.shtml)

## Limites restantes

1. Faire examiner les 29 datasets OBIS dans `obis_dataset_review_required.csv` avant d’élargir les données organisées aux occurrences correspondantes.
2. Continuer à surveiller la source NDBC roulante; elle ne fournit pas de transport push.
3. Le tableau des moyennes annuelles et toutes les valeurs de qualité sont reproductibles depuis les données brutes et les scripts du dépôt.

Le périmètre et les sources n’ont pas été élargis. Aucune suppression de fichier source ni aucun nettoyage de conteneur, image ou volume n’a été exécuté.

## Contrôle runtime et correctif streaming (26-12-2026, relevés 20:19–20:36 UTC)

Un contrôle post-audit en lecture seule a trouvé tous les services `marinewatch-*` actifs, `docker compose -p marinewatch config --quiet` valide, les six volumes historiques externes montés sous leurs noms physiques d’origine et les anciens conteneurs `marinewatch-codex-*` arrêtés mais conservés. HDFS contenait toujours 54 pages OBIS (1 082 640 124 octets) et les checkpoints persistants (427 répertoires, 1 497 fichiers, 80 533 octets). Les identités vérifiées sont le Cluster ID Kafka `MkU3OEVBNTcwNTJENDM2Qk` et le cluster Cassandra `marinewatch-codex`.

Ce contrôle a aussi révélé 59 redémarrages antérieurs du service Structured Streaming. Les logs montraient `TABLE_OR_VIEW_NOT_FOUND` pour le `MERGE` effectué depuis `foreachBatch`. Le code a été corrigé pour que la vue temporaire distincte par table soit résolue via `frame.sparkSession`. Après contrôle syntaxique, seul `structured-streaming` a été redémarré; les checkpoints n’ont pas été effacés. Au contrôle de 20:19 UTC, les tables comptaient 37 Bronze / 37 offsets distincts et 33 Silver / 33 `event_id` distincts. Le topic a ensuite avancé à l’offset 38; à 20:33 UTC, Bronze et Silver contenaient chacune 38 IDs distincts, avec 24 fenêtres Gold et 3 alertes. Au contrôle de 20:36 UTC, le consumer Cassandra était à l’offset 38 avec lag 0, Cassandra contenait 38 observations et Structured Streaming était resté actif environ 19 minutes, `RestartCount=0`. Aucun message synthétique n’a été injecté.

La surveillance prolongée s’est terminée à 20:42 UTC : `structured-streaming` était resté actif depuis 20:17:27, `RestartCount=0`, et les logs post-correctif ne contenaient aucune nouvelle exception. Le topic a avancé à l’offset 40; le groupe Cassandra était aussi à 40 (lag 0). Les tables mesuraient 40 Bronze/40 offsets uniques, 40 Silver/40 IDs uniques, 25 fenêtres et 3 alertes. Le checkpoint HDFS comptait 427 répertoires, 4 189 fichiers, 215 141 octets; Cassandra contenait 40 observations. Le poll NDBC de 20:39:16 réussissait, mais la dernière observation/highwater datait de 20:10 UTC, soit un retard de source d’environ 32 minutes. Ce délai ne remet pas en cause le lag Kafka nul et doit être présenté comme limite de fraîcheur.

Au même relevé, le topic restait mono-partition/RF1 et la dernière observation renvoyée par l’API datait de 19:40 UTC, environ 39 minutes avant le contrôle. La source NDBC roulante/pollée ne doit donc pas être présentée comme un flux push à fraîcheur garantie. Les commandes et preuves détaillées sont dans `reports/final_validation_report.md`.

## Vérification d’intégration en projet isolé — 27 décembre 2026

La sortie utilisateur de `scripts/run_cold_start_test.ps1 -LeaveRunning` se termine par `PASS: cold-start batch, Cassandra serving, marked simulator, Iceberg snapshots, and checkpoint-preserving restart completed.` Elle confirme Sqoop (109 lignes), Bronze (54 pages OBIS et cinq archives NOAA, empreintes toutes distinctes), Silver OBIS (263 175 lignes/IDs distincts), Silver NOAA (43 798 lignes/IDs distincts, deux rejets), la voie de simulation marquée (98 événements distincts avant reprise, 372 après reprise, zéro événement non marqué), le serving Cassandra via API, le dashboard HTTP 200, et deux snapshots Iceberg lisibles en Time Travel avec 263 175 lignes chacun. Le script a redémarré Structured Streaming et vérifié les deux chemins de checkpoint HDFS.

Cette preuve vient d’une sortie console fournie par l’utilisateur, non d’une exécution dans le terminal de l’agent. Les noms de volumes `marinewatch-coldstart_*` sont isolés des volumes historiques, mais les conteneurs apparaissent déjà créés depuis environ une heure; la sortie ne certifie donc pas que ces volumes étaient vierges. La numérotation des phases est incohérente (`1/8`…`7/8`, puis `8/9`, `9/9`). `-LeaveRunning` a été utilisé et laisse les services coldstart démarrés.

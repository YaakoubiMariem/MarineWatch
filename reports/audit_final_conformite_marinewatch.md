# Audit final de conformité — MarineWatch

## Addendum — audit du CDC prioritaire et plan de reprise (26-12-2026 21:21 UTC)

Le CDC `F:\Cahier des charges Big Data 2026-2027.docx` a été lu directement depuis le document Word. Il exige une plateforme bout en bout avec au moins 100 Mo bruts batch, Lakehouse Iceberg Bronze/Silver/Gold, flux Kafka + Spark Structured Streaming, Serving Cassandra de préférence, dashboard, démonstration et PDF détaillé. Le CDC est prioritaire sur les exercices particuliers des TP.

Cet addendum est un audit statique des fichiers du workspace et des preuves historiques déjà consignées. Il ne décrit pas une nouvelle validation runtime. Les mesures 1 084 128 465 octets, 40 offsets, 40 Silver, 25 fenêtres, 3 alertes, 40 observations Cassandra, lag 0 et stabilité d’environ 25 minutes sont celles du relevé du **26-12-2026 à 20:42 UTC** uniquement.

| Exigence CDC | État observé dans le projet | Preuve / limite | Correction à planifier |
|---|---|---|---|
| Sources historiques réelles ≥100 Mo et flux séparé | Conforme selon acquisition historique | `reports/acquisition_validation.json` et rapports d’acquisition; total déclaré 1 084 128 465 octets. Pas une mesure refaite à 21:21. | Préserver les originaux et fournir une commande de reconstitution/échantillon pour remise. |
| Compose reproductible; réutiliser les données existantes | Partiel | `docker-compose.yml` nomme chacun des six volumes physiques, mais les déclare `external: true`. Le démarrage à froid n’a pas été testé dans cette session. | Retirer `external: true` tout en gardant `name:`, après inspection réelle des volumes et validation config; vérifier les montages avant tout démarrage. Faire un Compose de test séparé, ports et volumes uniques. |
| Bronze batch Iceberg avant filtrage | Non conforme au chemin batch actuellement implémenté | `jobs/spark_batch.py` lit les fichiers OBIS/NOAA et écrit les tables directement dans `mw.silver.*`; il n’écrit pas de table Bronze Iceberg. Les bruts fichiers restent conservés, mais ne satisfont pas la couche Bronze Lakehouse exigée. | Ajouter des tables brutes Iceberg additives, sans remplacer les fichiers sources ni les tables existantes. Prévoir une migration/reprise uniquement après accord. |
| Silver typée, dédupliquée, contrôles géographiques/temporels et rejets comptés avec motifs | Partiel | Le batch exclut les datasets sans citation/droits et parse des valeurs NOAA manquantes, mais le code montré ne matérialise pas un registre exhaustif des lignes rejetées par motif, ni ne prouve une déduplication et un contrôle lat/lon/dates à chaque source. | Définir clés de déduplication, règles de plage/validité et table/requête de rejet avec motifs, puis tester sur entrées bornées. |
| Gold répond à la problématique métier | Partiel | Gold courant: espèce/année et NOAA annuel WTMP; le flux calcule fenêtres et alertes. L’indicateur commun d’évolution d’observations dans le polygone et périodes comparables avec température anormale n’est pas relié/démontré comme réponse métier intégrée. | Fixer les indicateurs, granularité, jointure temporelle/spatiale et limites d’interprétation avant code. |
| Batch et speed servis depuis Cassandra; dashboard via API, sans export JSON manuel | Non conforme | `jobs/export_dashboard_metrics.py` écrit `reports/dashboard/batch_metrics.json`; `services/api/app.py` le relit. L’API lit Cassandra pour les indicateurs live, mais aucune écriture/lecture Cassandra des agrégats Gold batch n’est montrée. | Ajouter un chargement idempotent des résultats batch vers des tables Cassandra dédiées et des endpoints API; faire lire les deux parcours au dashboard avec source/horodatage visibles. |
| Simulateur Kafka distinct et marqué, jusqu’au dashboard | Non démontré | Le producer existant lit le fichier réel NOAA. Aucun simulateur clairement séparé avec marqueur d’origine n’a été repéré dans `services/`, `jobs/` ou `docker-compose.yml`. Les tests synthétiques identifiés sont des tests unitaires, pas un flux démo. | Concevoir un topic et un producteur de démonstration distincts, étiqueter `source_type=simulation`, et interdire toute écriture vers topic/table scientifique. |
| Checkpoints, watermark et reprise sans doublon | Partiel à conforme sur l’exécution historique | Checkpoints et watermark sont présents dans `jobs/streaming/noaa_structured_streaming.py`; l’observation du 20:42 UTC a montré offsets/IDs uniques. Il n’y a pas dans les preuves l’essai de reprise demandé par CDC démarrage à froid/arrêt-reprise de bout en bout. | Tester le redémarrage uniquement dans Compose de test isolé; pour production, planifier essai de reprise sans effacer checkpoints. |
| Dashboard rafraîchi automatiquement toutes les 10 s | Non conforme | `services/dashboard/app.py` effectue des appels API à l’exécution du script Streamlit, sans mécanisme de rafraîchissement périodique configuré. | Ajouter un rafraîchissement 10 s compatible avec la version Streamlit utilisée; vérifier la charge et afficher l’heure d’observation et l’heure de rafraîchissement. |
| Iceberg snapshots et Time Travel | Non démontré | Code batch emploie Iceberg, mais aucun contrôle de snapshot/lecture temporelle n’a été trouvé dans les preuves; les rapports antérieurs le classent en partie. | Prouver `snapshots` et une lecture as-of en read-only sur table existante; tester rollback seulement sur table de lab dédiée. |
| Kafka à 3 brokers / 3 partitions / RF3 / min ISR2 si ressources environ 12 Go | Écart à justifier | Compose principal définit un seul nœud Kafka; la preuve historique dit topic 1 partition/RF1. Le poste a été précédemment rapporté à 15,47 GiB de mémoire Docker totale et héberge plusieurs stacks; aucune mesure récente de mémoire libre n’est disponible. | Ne pas modifier le cluster persistant. Mesurer les ressources avant décision; si insuffisantes ou partage risqué, conserver un broker et justifier dans le rapport; sinon bâtir une topologie isolée. |
| Test à froid, batch, flux, reprise, Cassandra | Non conforme/non démontré | Aucun test de démarrage à froid avec volumes vierges dans un projet Compose distinct n’est documenté. Les validations de plateforme existante sont historiques et ne prouvent pas ce scénario. | Créer un Compose de qualification avec noms/ports/volumes propres; tester ingestion batch, flux simulé, arrêt/reprise et contenu Cassandra; conserver logs et inventaire. |
| PDF détaillé, captures authentiques, démo 10 min | Partiel | Le rapport académique source/PDF et le guide de démo existent, mais les captures runtime ne sont pas intégrées; le guide précédent vise 15–20 minutes et doit être recalé sur 10 min. | Développer le rapport depuis preuves actualisées, garder des emplacements de captures à prendre par l’utilisateur et livrer un déroulé chronométré de 10 min. |
| ZIP propre | Non démontré | Aucun ZIP de remise propre n’est attesté. Les données volumineuses, caches, `state/tmp/warehouse` doivent être exclus; le code et petits échantillons utiles doivent rester. | Préparer un manifeste d’inclusion/exclusion et construire/inspecter l’archive après tests et accord. |

### Liens et limites de l’audit

- Le contenu du CDC local est accessible et a été lu.
- L’accès réseau aux pages externes n’est pas disponible dans l’environnement actuel; les liens fournis n’ont donc pas été revalidés en direct pour cet addendum. Le lien TP1 `2025-11-07-bigDataTp1` est déjà signalé dans l’audit antérieur comme ne désignant pas le TP Big Data Hadoop; la page Hadoop/MapReduce utilisée antérieurement est `https://mariemzaouali.github.io/2024-11-11-bigDataTp1/`. Les références TP2–TP4 sont celles de l’audit précédent, sans nouvelle vérification live ici.
- Le diagnostic Docker présent est uniquement statique : le chemin Docker standard renvoie un refus d’accès dans cette session. Aucun daemon, volume ou conteneur n’a été inspecté au cours de ce nouvel audit.

### Verdict d’audit CDC

**Pas encore prêt au regard du CDC complet.** Le volume et les fonctions principales sont documentés avec mesures historiques, mais Bronze batch, service Cassandra des métriques batch, simulateur identifié, rafraîchissement 10 secondes, preuve Iceberg Time Travel, test à froid/reprise, captures et ZIP restent à faire ou à démontrer. Aucune correction fonctionnelle n’est appliquée dans cet addendum; l’étape suivante attend l’accord explicite de l’utilisateur.

## Addendum de suivi après autorisation (26-12-2026 22:02 UTC)

L’utilisateur a autorisé l’implémentation du plan, avec test en environnement séparé avant toute action susceptible de modifier durablement les tables/volumes historiques. La copie pré-modification est hors projet. Le CLI Docker reste inaccessible; aucun `volume ls` ou `compose config` n’a donc fourni de sortie réelle.

Des changements de fichiers ont été écrits pour les six étapes CDC : suppression des six drapeaux `external: true` sans changement des noms physiques; pipeline batch Iceberg Bronze/Silver/Gold additif; API/Cassandra de serving batch; topic et keyspace simulés distincts; rafraîchissement Streamlit 10 s; vérification snapshots read-only; générateur et orchestrateur de cold start isolé. Ces éléments sont **implémentés mais non testés**. Vérification statique : les noms des six volumes correspondent à la copie et aucun `external: true` ne reste. Le Compose froid a été généré par PowerShell, mais aucun parseur YAML/Compose n’a validé le résultat. Aucun service ni table persistante n’a été démarré/écrit.

Le PDF de travail existant est antérieur à ces changements. La tentative de rendu Edge headless a échoué avant de produire un nouveau PDF; le hash du document courant reste identique à celui de la sauvegarde. Un ZIP préliminaire est créé (59 entrées, 109 712 octets, aucune entrée interdite); il exclut le PDF obsolète et contient une note demandant sa régénération.

**Date de l’audit :** 26 décembre 2026  
**Périmètre vérifié :** OBIS 2000–2004, polygone marin du golfe du Mexique, NDBC 42001, Lakehouse + Lambda.  
**Sources de critères :** `F:\Cahier des charges Big Data 2026-2027.docx` (fichier officiel fourni, 24 799 octets, daté du 26-12-2026) et les pages pédagogiques référencées ci-dessous. Le fichier texte de mission fourni par l’utilisateur définit la procédure de cet audit; il ne remplace pas les critères du cahier des charges.

## 1. Résumé exécutif

MarineWatch est une plateforme fonctionnelle pour son cas scientifique : les sources réelles ont été acquises et documentées; les rapports existants consignent 538 039 occurrences OBIS et 1 084 128 465 octets bruts cumulés, cinq fichiers historiques NOAA de 42001 et un instantané de la source roulante, des traitements MapReduce et Spark/Iceberg, ainsi qu’un flux Kafka/Spark Structured Streaming/Cassandra/API/dashboard. Les validations documentées du 26-12-2026 sont substantielles.

Le projet n’est toutefois pas démontré conforme aux quatre TP dans leur détail. Les éléments pédagogiques demandés (WordCount Java et exercices Census du TP1; exercices Hive/stockages/partition/bucket/Sqoop du TP2; exercices Spark/restaurant, configurations Kafka à trois nœuds et événements `orders` du TP3) ne sont pas présents dans le dépôt. Certaines capacités correspondantes existent sous une forme MarineWatch différente, mais elles ne prouvent pas l’exécution des manipulations prescrites. Le scénario et les réponses de soutenance sont préparés mais n’ont pas encore été répétés; le PDF de travail n’a pas de captures runtime.

La première tentative d’accès à Docker a été refusée par le sandbox; une exécution explicitement limitée aux commandes de lecture a ensuite permis de vérifier l’état courant. À 20:42 UTC le 26-12-2026, Structured Streaming était actif depuis 20:17:27 (environ 25 minutes), compteur 0 redémarrage; il avait traité des micro-batches réels, Kafka/consumer Cassandra étaient à l’offset 40 avec lag 0, et les checkpoints HDFS étaient conservés. La suite automatisée a aussi réussi. Les écarts académiques des TP demeurent.

**Verdict : PROJET INCOMPLET : CORRECTIONS IMPORTANTES.** Le socle MarineWatch fonctionne selon les traces disponibles, mais la conformité des TP et les livrables académiques ne sont pas encore suffisamment démontrés.

## 2. Références et résolution des liens de TP

Le cahier des charges demande une plateforme pédagogique réunissant traitement batch historique et flux, au moins 100 Mo bruts réels, ingestion, stockage, transformations, service et visualisation. Il cite Hadoop/Hive/Spark/Kafka, un Lakehouse Iceberg Bronze/Silver/Gold, Kafka + Spark Structured Streaming et une vue de service (Cassandra de préférence). Il attend un rapport détaillé, une plateforme fonctionnelle, une démonstration et une soutenance. Les fonctions optionnelles (anomalies, Airflow, monitoring supplémentaire) ne sont pas traitées comme obligatoires sauf lorsque la plateforme les annonce.

Les URL de TP1 et TP3 dans la mission ne donnent pas les pages Big Data attendues : le lien TP1 `2025-11-07-bigDataTp1` conduit au sujet client-serveur; la page TP3 `2026-06-12-bigDataTp3` est inaccessible (404). Pour ne pas supposer leur contenu, les critères détaillés de TP1 et TP3 sont pris sur les pages Big Data officielles accessibles du site de l’enseignante : [TP1 Hadoop/MapReduce/YARN](https://mariemzaouali.github.io/2024-11-11-bigDataTp1/), [TP2 Hive et Iceberg](https://mariemzaouali.github.io/2026-11-17-bigDataTp2/), [TP3 Spark, Iceberg et Kafka KRaft](https://mariemzaouali.github.io/2026-12-06-bigDataTp3/) et [TP4 architecture Lambda](https://mariemzaouali.github.io/2025-12-09-bigDataTp4/). Le TP3 accessible est la page plus récente affichée dans l’index du cours. Cette substitution de références est explicitée; elle ne prétend pas que les URL erronées de la mission fonctionnent.

## 3. État réel du dépôt et preuves disponibles

- Compose définit `name: marinewatch`, le réseau `marinewatch-net` et les six volumes externes nommés `marinewatch-codex_*`. Les noms d’image Hadoop/Hive et identités de clusters qui contiennent `marinewatch-codex` sont distincts du nom du projet et sont conservés intentionnellement.
- Les fichiers bruts locaux sont inventoriés sous `data/raw/` : 54 pages OBIS JSON, cinq archives NOAA historiques et un fichier NOAA temps réel. Les rapports enregistrent 1 082 640 124 octets OBIS, 875 273 octets historiques NOAA et 613 068 octets pour l’instantané NOAA, soit 1 084 128 465 octets cumulés. Il s’agit d’octets de sources archivées selon les manifestes et rapports, et non d’un ajout de copies transformées au volume brut.
- `reports/implementation_report.md`, `reports/data_acquisition_report.md`, `reports/data_quality_report.md`, `reports/docker_rename_migration_report.md` et `reports/final_validation_report.md` consignent les comptes et tests. Les tables batch observées sont `mw.silver.obis_occurrences` (263 175), `mw.gold.obis_species_year` (5 055), `mw.silver.noaa_42001_hourly` (43 798), `mw.gold.noaa_42001_yearly` (5). Au dernier relevé de 20:42 UTC après correction : 40 lignes Bronze (40 offsets uniques), 40 lignes Silver (40 `event_id` distincts), 25 fenêtres Gold et 3 alertes. Les anciens 33/32/37/38 sont des mesures historiques intermédiaires.
- Une restriction documentée de licence/citation laisse 29 jeux OBIS hors des tables organisées; les originaux restent conservés. C’est une limite de couverture Silver/Gold, pas une suppression des sources.
- Les tests consignés : Compose config, six tests unitaires de livraison Kafka, tests Spark d’anomalies sur lignes de test en mémoire, vérifications d’API/Kafka/Cassandra/dashboard et comptes Hive. Le rapport décrit également un job MapReduce réussi, `job_1798293636109_0004`, 538 039 entrées mapper/reducer et 9 782 groupes de sortie.
- Contrôles runtime en lecture seule : Compose `config --quiet` OK; client/engine 29.9.3, Compose 5.7.0; conteneurs du projet actifs; topic Kafka, Cassandra, API, dashboard, Spark UI et HDFS consultés. Six volumes externes inspectés avec leurs mêmes noms physiques; anciens conteneurs `marinewatch-codex-*` toujours arrêtés.
- Le code de streaming a d’abord échoué sur une `TABLE_OR_VIEW_NOT_FOUND` lors du `MERGE`; le correctif final utilise `frame.sparkSession` pour créer et résoudre la vue unique de chaque table. Le conteneur est resté actif environ 25 minutes depuis son démarrage corrigé, compteur 0; Kafka est passé de l’offset suivant 38 à 40, 40 offsets Bronze et 40 IDs Silver distincts; consumer Cassandra lag 0 et 40 observations Cassandra. Les logs post-correctif ne montrent que des micro-batches traités, sans exception.
- Runtime complémentaire : checkpoint HDFS 427 répertoires, 4 189 fichiers, 215 141 octets à 20:42 UTC; topic `noaa-42001-observations` 1 partition/RF1; Kafka Cluster ID `MkU3OEVBNTcwNTJENDM2Qk`; Cassandra cluster `marinewatch-codex`; API `/health` et dashboard HTTP 200. Le producteur sondait correctement NDBC à 20:39 UTC mais son highwater et sa dernière observation restaient à 20:10 UTC; l’API live n’est donc pas instantanée.

## 4. Tableau de conformité au cahier des charges

| Exigence | Preuve et résultat disponible | Statut | Écart et correction recommandée |
|---|---|---|---|
| Domaine, objectif et périmètre scientifique défini | Données OBIS du Golfe, NOAA 42001 et documentation projet | CONFORME ET TESTÉ | Maintenir les bornes temporelles, polygone et station. |
| Au moins 100 Mo de données brutes réelles | Rapports/manifeste : 1 084 128 465 octets de sources OBIS + NOAA | CONFORME ET TESTÉ | Reproduire l’inventaire depuis les manifestes dans le rapport final académique. |
| Provenance, intégrité et qualité des sources | `data/raw/*`, manifestes, requête OBIS, qualité, exclusions/licences documentés | CONFORME ET TESTÉ | Compléter la revue de 29 jeux avant leur intégration Silver/Gold. |
| Bronze/Silver/Gold Iceberg | Tables batch et streaming consignées; Silver filtrée; Gold agrégée | PARTIELLEMENT CONFORME | Bronze historique canonique non clairement matérialisée pour les deux sources; le fichier brut OBIS est HDFS/JSON, les tables de nom `mw.*` sont en couches Silver/Gold. Définir et prouver la couche Bronze historique sans remplacer les tables. |
| HDFS, YARN et véritable MapReduce | Rapport donne job réel, volume d’entrée et groupes/sortie; HDFS/YARN consultés durant ce contrôle | CONFORME ET TESTÉ | Le job MapReduce n’a pas été relancé pour éviter de créer un autre répertoire de résultat; preuve de sa précédente exécution conservée. |
| Hive et Iceberg, requêtes analytiques | Rapports et scripts Spark/Hive montrent tables et comptes | PARTIELLEMENT CONFORME | Absence de preuve des manipulations pédagogiques spécifiques TP2 (formats, types de tables, bucket/partition, Time Travel/Rollback, Sqoop). |
| Spark batch, intégration Iceberg/Hive | `jobs/spark_batch.py`, rapports de comptes et d’agrégats | CONFORME ET TESTÉ | Documenter un extrait de requête et résultats reproductibles dans le rapport académique. |
| Kafka KRaft, persistance et producteurs/consommateurs | Compose Kafka, topic 42001, code producer/consumer, tests et données de service | CONFORME ET TESTÉ | Cluster mono-broker, une partition d’après la configuration; les garanties de réplication sont limitées à 1. |
| Structured Streaming, checkpoint, watermark, déduplication et fenêtres | `jobs/streaming/noaa_structured_streaming.py`, checkpoints HDFS, comptes après correction | CONFORME ET TESTÉ | Environ 25 min actif sans redémarrage, offset 40 et lag 0, 40 offsets/IDs distincts; source NDBC est polling d’un fichier roulant, pas push capteur. |
| Cassandra et vue de service/API/dashboard | `services/api`, Cassandra, dashboard; rapports de vérifications et endpoints | CONFORME ET TESTÉ | Le chemin historique batch dashboard passe par l’export JSON métrique; le flux alimente les vues Cassandra. Documenter cette séparation. |
| Architecture batch + speed + serving Lambda | Chemins batch et streaming présents, résultats Iceberg et Cassandra | PARTIELLEMENT CONFORME | L’unification des résultats batch et streaming en une vue servie unique n’est pas montrée; dashboard batch/streaming emploie deux sources de service. Démontrer leur lecture conjointe et leurs horodatages distincts. |
| Reproductibilité et déploiement Compose durable | Compose config réussit; les 17 conteneurs actifs, les six montages et le réseau ont été consultés | CONFORME ET TESTÉ | Le service streaming est stable environ 25 minutes, compteur à zéro depuis le démarrage corrigé, y compris pendant la suite de tests; l’ancien historique de 59 redémarrages est corrigé. |
| Rapport PDF détaillé avec architecture, résultats, captures et bibliographie | PDF de travail 3 pages généré et rendu contrôlé; bibliographie et résultats présents, sans captures runtime | PARTIELLEMENT CONFORME | Ajouter captures authentiques et détailler davantage les manipulations TP avant version de remise. |
| Démonstration et soutenance préparées | `reports/demo_soutenance_marinewatch.md` contient scénario et questions/réponses; pas encore répété oralement | IMPLÉMENTÉ MAIS NON TESTÉ | Répéter la démonstration et mettre à jour les résultats/horodatages. |

## 5. TP1 — Hadoop, MapReduce et YARN

| Manipulation / critère officiel | Évidence MarineWatch | Statut | Écart / action |
|---|---|---|---|
| Démarrer et configurer Hadoop, NameNode/DataNode(s), YARN | Compose contient NameNode, DataNode, ResourceManager, NodeManager et HistoryServer dans le profil `mapreduce`; migration report décrit les anciens/nouveaux conteneurs et contrôles. | CONFORME ET TESTÉ | Contrôle runtime non renouvelé dans cette session; conserver les preuves datées. |
| Manipuler des fichiers HDFS (`purchases.txt`, lecture/listage/tail dans le TP) | HDFS brut OBIS est utilisé; pas de `purchases.txt` ou preuve des commandes d’exercice trouvée. | PARTIELLEMENT CONFORME | Ajouter une démonstration HDFS sur des données projet réelles, et signaler distinctement l’exercice TP non reproduit. |
| WordCount Java en local puis soumission au cluster | `jobs/obis_mapper.py` / `obis_reducer.py` réalisent un comptage distribué personnalisé; pas de projet WordCount Java/Maven ni preuve locale. | PARTIELLEMENT CONFORME | Le job scientifique ne remplace pas la preuve de l’exercice Java prescrit; ajouter un exercice isolé seulement si les ressources officielles le permettent. |
| Census Income : moyenne des heures par état civil, combiner/NumPair et analyse par niveau d’étude | Aucun dataset/code Census ou résultat correspondant dans le dépôt. | NON IMPLÉMENTÉ | Rechercher le jeu officiel et implémenter dans espace de TP isolé; ne pas mélanger aux données MarineWatch. |
| Job MapReduce propre au projet | Rapport documente `job_1798293636109_0004`, 538 039 observations, 9 782 clés année/nom scientifique, sortie 244 860 octets. | CONFORME ET TESTÉ | Preuve réelle dans rapport d’implémentation; compléter par captures/logs dans le rapport académique. |
| Ajouter un second DataNode (exercice facultatif) | Un seul service `datanode` déclaré. | NON APPLICABLE, AVEC JUSTIFICATION | La page de TP présente cet ajout comme optionnel; l’architecture locale avec réplication 1 n’en dépend pas. |

## 6. TP2 — Hive, Hadoop, Sqoop et Iceberg

| Manipulation / critère officiel | Évidence MarineWatch | Statut | Écart / action |
|---|---|---|---|
| Démarrer HiveServer2 et diagnostiquer Hive | Hive metastore/Server déclarés profil `batch`; tests Hive rapportés. | CONFORME ET TESTÉ | Lancer non retenté dans cette session. |
| Tables délimitées/TextFile et requêtes HQL de base, données `jobs` | Tables analytiques Iceberg NOAA/OBIS attestées; table d’exercice et résultat HQL `jobs` absents. | PARTIELLEMENT CONFORME | La capacité SQL existe, mais pas la manipulation TP exacte. Ajouter une preuve de type et requêtes adaptées en schéma TP. |
| Managed vs external, suppression/recréation avec contrôle de persistance | Aucune trace de table d’exercice ou résultat de ce test dans scripts/rapports. | NON IMPLÉMENTÉ | Ajouter exercice non destructif sur table dédiée, conserver les tables d’origine. |
| Comparaison TextFile / Parquet / ORC, EXPLAIN/CBO/PPD | Aucun script/rapport de comparaison trouvé. | NON IMPLÉMENTÉ | Mesurer ces formats sur un échantillon d’exercice isolé et consigner le plan. |
| LOCATION personnalisée, LIKE/INSERT, DESCRIBE/ALTER | Pas de preuve d’exercice spécifique. | NON IMPLÉMENTÉ | Compléter en schéma TP sans toucher aux tables scientifiques. |
| Partition dynamique par pays et bucket de huit fichiers / TABLESAMPLE | Aucune table `customers`, partition pays ou table bucketée trouvée. | NON IMPLÉMENTÉ | Ajouter les exercices prescrits avec jeu d’exercice officiel. |
| Sqoop + PostgreSQL : import relationnel | PostgreSQL n’est que le backend du Hive Metastore; aucun schéma source Sqoop, client Sqoop ou import `order_detail` identifié. | NON IMPLÉMENTÉ | Le TP demande bien cet exercice; ne pas le considérer N/A. Ajouter une source pédagogique officielle isolée, sans remplacer ou présenter comme source MarineWatch. |
| Iceberg v2, snapshots, Time Travel, rollback | Tables Iceberg et métadonnées existent; rapports ne montrent ni requête Time Travel ni rollback/test d’évolution. | PARTIELLEMENT CONFORME | Matérialiser une preuve read-only des snapshots puis un essai rollback sur table de TP jetable/non scientifique. Ne jamais rollback une table actuelle. |
| Bronze/Silver/Gold, déduplication, partitions cachées, qualité et agrégat Gold du TP | MarineWatch a des tables Silver/Gold, déduplication et fenêtres streaming; les tables `lab3`, restaurants/orders du sujet ne sont pas présentes. | PARTIELLEMENT CONFORME | Capacités métier analogues mais exercices/data du TP absents; séparer explicitement ce qui est démontré. |

## 7. TP3 — Spark, Iceberg et Kafka KRaft

| Manipulation / critère officiel | Évidence MarineWatch | Statut | Écart / action |
|---|---|---|---|
| Spark RDD et DataFrame, batch `spark-submit` | Spark Master/Worker et job batch Iceberg présents; tests réels de tables consignés. Pas de preuve d’exercice WordCount RDD/DataFrame. | PARTIELLEMENT CONFORME | Ajouter exercice de structure RDD/DataFrame ou démontrer celui du TP sans prétendre qu’un job métier le remplace. |
| Spark SQL lit Iceberg et agrège les données de restaurants (`revenue_by_city`, top 3, second calcul) | Aucune table restaurant ni job `restaurant_revenue.py`. | NON IMPLÉMENTÉ | Jeu et commandes précis du TP manquants; ajouter isolément à partir des données officielles. |
| KRaft à trois nœuds, 3 partitions, RF=3, min ISR=2 | Compose n’a qu’un service Kafka KRaft combinant broker/controller. Le rapport de topic ne documente pas la topologie prescrite; les paramètres globaux sont réplication 1/min ISR 1. | PARTIELLEMENT CONFORME | Kafka réel fonctionne mais ne satisfait pas haute disponibilité du TP. Conversion de l’instance existante avec volume KRaft persistant serait risquée; aucune reconfiguration de quorum n’est faite pendant cet audit. Une décision de migration non destructive et un plan de retour sont requis avant ce changement. |
| Topics hello/orders, producteur/consommateur, partitions, rééquilibrage/lag et livraison `acks=all` | Topic MarineWatch `noaa-42001-observations`; tests producteur/consommateur et ack existent; pas d’exercices hello/orders ni rapport lag/rebalance. | PARTIELLEMENT CONFORME | Les essais MarineWatch sont réels, mais les exercices exacts TP sont absents. |
| Spark Structured Streaming Kafka → Iceberg avec checkpoint HDFS, lecture Hive et reprise | `noaa_structured_streaming.py`, trois checkpoints HDFS; après correction 40 Bronze offsets uniques, 40 Silver IDs uniques, 25 fenêtres, 3 alertes. | CONFORME ET TESTÉ | Service observé stable environ 25 min, `RestartCount=0` depuis 20:17:27; checkpoint HDFS conservé. Topic end offset et consumer Cassandra sont à 40, lag 0. |
| Producteur d’événements de commande, fenêtre 30 s, stream-static join et exercices orders Bronze/Silver/Gold | Code et tables pour observations NOAA/WTMP, pas pour les événements de commande/restaurants du TP. | PARTIELLEMENT CONFORME | Pattern streaming analogue; exercices TP exacts manquants. |

## 8. TP4 — Architecture Lambda

La page accessible décrit les couches Batch Processing, Speed Processing et Serving. Elle porte sur une application intégrée Big Data, Kafka, Spark Streaming et Cassandra.

| Critère / manipulation publiée | Évidence MarineWatch | Statut | Écart / action |
|---|---|---|---|
| Batch processing sur données historiques | OBIS/NOAA bruts, MapReduce et Spark batch/Iceberg avec résultats documentés. | CONFORME ET TESTÉ | Rassembler sortie et captures dans le rapport de remise. |
| Speed processing par Kafka et Spark Streaming | Producteur de polling NOAA, topic KRaft, Structured Streaming, déduplication, watermark, fenêtres et alertes. | CONFORME ET TESTÉ | Expliquer le polling du fichier roulant et les limites d’une source non push. |
| Serving et persistance NoSQL Cassandra | Consommateur et API alimentent Cassandra; endpoints/API/dashboard vérifiés selon rapport. | CONFORME ET TESTÉ | Documenter le chemin de chaque indicateur et son retard de fraîcheur. |
| Résultats Batch et Speed réunis pour consultation | Dashboard batch lit des métriques exportées; indicateurs live lisent Cassandra. Il n’est pas démontré qu’une vue unifiée compare explicitement les deux couches. | PARTIELLEMENT CONFORME | Préparer une démonstration honnête des deux voies et, si nécessaire, une vue combinée additive sans écraser le batch. |
| Application et démonstration de bout en bout | Code et plateforme présents; scénario/Q&R écrits mais non répétés oralement. | IMPLÉMENTÉ MAIS NON TESTÉ | Répéter la procédure de démonstration avec sorties réelles à jour. |

## 9. Preuves techniques, tests exécutés et non exécutés

### Preuves présentes dans le dépôt

1. Sources : `reports/data_acquisition_report.md`, `reports/data_quality_report.md`, `reports/obis_dataset_exclusions.md`, manifestes sous `data/raw/`.
2. Batch : `jobs/obis_mapper.py`, `jobs/obis_reducer.py`, `jobs/spark_batch.py`, scripts `submit_mapreduce.ps1` et `submit_spark_batch.ps1`, résultats chiffrés dans `reports/implementation_report.md`.
3. Lambda : `services/api/noaa_producer.py`, `services/api/noaa_consumer.py`, `jobs/streaming/noaa_structured_streaming.py`, Cassandra/API/dashboard et `docs/streaming.md`.
4. Infrastructure/persistance : `docker-compose.yml` et `reports/docker_rename_migration_report.md` documentent projet, réseau, noms physiques des six volumes et identités de cluster maintenues.
5. Qualité/tests : `scripts/test_project.ps1`, `tests/test_kafka_delivery.py`, `tests/test_anomaly_detection_spark.py`, `reports/final_validation_report.md`.

### Tests consignés dans les rapports antérieurs

| Test | Résultat rapporté | Vérification actuelle |
|---|---|---|
| `docker compose -p marinewatch config --quiet` | Succès à 20:12 UTC | Rejoué en lecture seule. |
| Suite `scripts/test_project.ps1` | 6 tests Kafka, tests Spark anomalies, API/Kafka/Cassandra/dashboard et requêtes batch Hive | Rejouée; toutes les étapes PASS. |
| Job MapReduce | Job `job_1798293636109_0004` terminé; 538 039 occurrences vers 9 782 groupes | Rapport consulté; non rejoué. |
| Reprise Structured Streaming | Initialement 59 redémarrages et `TABLE_OR_VIEW_NOT_FOUND`; correction de la session de `MERGE` effectuée | Au relevé final 20:42 UTC, service actif depuis 20:17:27 (environ 25 min), RestartCount 0; checkpoints préservés; 40 offsets Bronze et 40 IDs Silver uniques, fenêtres 25, alertes 3; consumer lag 0. |
| Contrôle des volumes et services après renommage | Six volumes physiques réutilisés; anciens conteneurs conservés | Reconfirmés : six `marinewatch-codex_*`, anciens conteneurs arrêtés, 17 nouveaux conteneurs actifs. |

**Test de lecture ayant échoué puis réussi :** une première requête Hive utilisait `rows`, réservé par Hive; elle a été relancée avec l’alias `row_count` et a réussi. Aucun DDL/DML n’a été exécuté.

**Non testés dans cette session :** nouveau job MapReduce, captures runtime et exécutions complètes des exercices TP1–TP4. La suite `scripts/test_project.ps1` a été rejouée. Kafka a avancé du prochain offset 38 à 40 pendant la surveillance, et le consumer est à 40 avec lag 0. Aucun message synthétique n’a été publié.

## 10. Fonctionnalités manquantes et risques

- Les exercices de données obligatoires des TP1 à TP3 ne sont pas implémentés ni prouvés avec leurs jeux et noms de tables de TP. Les traitements MarineWatch prouvent des compétences apparentées, pas automatiquement la conformité de chaque exercice.
- Le TP2 exige Sqoop/PostgreSQL; PostgreSQL actuel sert le metastore Hive, et ce n’est pas une preuve d’import Sqoop depuis une base de données source.
- L’instance Kafka persistante est un broker/controller unique; le quorum trois nœuds et RF=3 du TP3 n’y sont pas démontrés. Reconfigurer un cluster KRaft existant peut toucher aux métadonnées et doit être traité avec un plan de migration conservant le volume et le cluster ID.
- Le traitement batch OBIS ne comprend pas les 29 jeux en revue citation/licence. Les bruts restent intacts; élargir Silver avant revue aurait un risque de conformité de réutilisation.
- Un PDF source et un scénario/Q&R ont été créés dans cette finalisation, mais aucune capture d’écran runtime datée n’est encore intégrée.
- NDBC est un fichier roulant et le dernier événement exposé par l’API avait environ 39 minutes au moment de la mesure; la fraîcheur du dashboard dépend des mises à jour du fichier source.
- Le fichier `reports/final_validation_report.md` existant est une validation technique MarineWatch, non une validation académique de l’ensemble des TPs. Le README est informatif mais ne remplace pas le rapport PDF demandé.

## 11. Livrables académiques

| Livrable/élément | État | Statut | Action |
|---|---|---|---|
| Problématique, objectifs et périmètre | Assemblés dans `rapport_academique_marinewatch.md` | CONFORME ET TESTÉ | Vérifié contre les rapports de source et périmètre scientifique. |
| Sources, licence/citation, qualité | Rapports et données d’acquisition présents | CONFORME ET TESTÉ | Inclure citations OBIS et NDBC et statut des 29 jeux. |
| Architecture et technologies | `docs/architecture.md` et README | CONFORME ET TESTÉ | Illustrer les chemins Batch/Speed/Serving et le checkpoint. |
| Traitements et résultats chiffrés | Rapport source et validation runtime mis à jour | CONFORME ET TESTÉ | Intégrer les résultats, tests et limites dans la soutenance. |
| Captures et démonstration | Scénario et liste de captures présents; captures runtime pas encore prises | PARTIELLEMENT CONFORME | Répéter dans une session d’oral et ajouter des captures authentiques. |
| Difficultés, limites, conclusion/perspectives | Assemblées dans le rapport source | CONFORME ET TESTÉ | Relecture finale de forme encore nécessaire. |
| Rapport PDF final et bibliographie | PDF de travail 3 pages généré et rendu contrôlé; pas de captures | PARTIELLEMENT CONFORME | Compléter le rapport et exporter la version finale après captures runtime. |
| Questions/réponses de soutenance | Liste dans `demo_soutenance_marinewatch.md` | IMPLÉMENTÉ MAIS NON TESTÉ | Répéter les réponses à l’oral et mettre à jour après TP restants. |

## 12. Corrections nécessaires, par priorité

1. **P0 — preuve académique :** rapport source/PDF de travail et fiche de démonstration créés. Priorité restante : capturer des preuves runtime authentiques, enrichir le PDF, et répéter le scénario.
2. **P1 — TP1–TP3 :** inventorier les jeux d’exercice officiels accessibles et ajouter les manipulations non présentes dans un espace isolé, sans écraser les données scientifiques. En premier, TP2 Sqoop/PostgreSQL et les formats/partition/bucket/Iceberg; TP1 Census/WordCount; TP3 Spark restaurant et Kafka/RF3. Les opérations sur le cluster Kafka persistant sont bloquées jusqu’à un plan non destructif validé et un accès Docker autorisé.
3. **P1 — TP4/architecture :** démontrer le Serving de manière lisible et les deux chemins batch/streaming ensemble, en gardant les sources et temporalités distinguées.
4. **P2 — couverture OBIS :** revue des 29 jeux de citation/droits avant transformation; aucune acquisition supplémentaire requise.
5. **P2 — reproductibilité :** la suite automatisée et le contrôle runtime ont été rejoués; captures et exercices TP restent à réaliser sans réinitialiser volumes ou services.
6. **P3 — amélioration facultative :** surveillance/alerting des composants, hors conformité indispensable à ce stade.

## 13. Verdict académique

**PROJET INCOMPLET : CORRECTIONS IMPORTANTES.** Les données, les traitements scientifiques et le socle Lambda ont des preuves runtime; le correctif streaming a traité des micro-batches réels sans effacer les checkpoints. Un PDF de travail et un support de démonstration sont créés. Plusieurs exercices TP restent absents, Kafka demeure mono-broker et les captures runtime doivent encore être intégrées à une version complète du rapport.

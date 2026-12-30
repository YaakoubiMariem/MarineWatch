# MarineWatch — Plateforme Big Data de surveillance marine

## Rapport de projet (mise à jour, 27 décembre 2026)

### Résumé

MarineWatch rassemble des occurrences de biodiversité marine OBIS dans un polygone maritime du golfe du Mexique entre 2000 et 2004 et des observations de la bouée NDBC 42001. La plateforme associe stockage HDFS, traitement Hadoop MapReduce et Spark, tables Iceberg consultables par Hive, puis un chemin Lambda Kafka / Spark Structured Streaming / Cassandra / API / dashboard. Les manifestes et rapports présents comptabilisent 1 084 128 465 octets de sources brutes réelles. Ce rapport distingue les résultats déjà mesurés des objectifs académiques qui restent à compléter.

Mise à jour du 27 décembre 2026 : la dernière sortie de la suite coldstart finit par `PASS` et confirme Sqoop, le batch, le serving Cassandra via API, le dashboard, le chemin simulé marqué, Iceberg Time Travel et les checkpoints après redémarrage. Les mesures et les limites précises figurent en fin de rapport. La sortie ne prouve pas que les volumes isolés étaient vierges au début de cette dernière exécution.

### 1. Problématique et objectifs

Les observations biologiques sont distribuées et hétérogènes; les mesures océaniques suivent une autre cadence et une autre structure. Le projet vise à rendre ces données traçables, à agréger les séries historiques et à exposer les nouvelles observations traitées en continu. Le résultat reste descriptif : les comptes d’occurrences ne sont pas des estimations de population et une alerte de température n’est pas une conclusion écologique.

Périmètre fixe : OBIS 2000–2004 inclus, polygone marin du Golfe du Mexique, NOAA station 42001, objectif supérieur à 100 Mo bruts réels, architecture Lakehouse + Lambda.

### 2. Sources, provenance et qualité

Les 54 réponses JSON de l’API OBIS contiennent 538 039 occurrences et 538 039 UUID distincts selon le manifeste de collecte. La requête utilise les bornes de date et le polygone côtier documenté dans `data/raw/obis/query.json`; le filtre `exclude=ON_LAND` écarte les occurrences signalées sur terre. Le contour GCOOS de la région du Golfe est documenté dans `reports/data_acquisition_report.md` avec sa simplification et sa provenance.

Les cinq fichiers NDBC standard met de la bouée 42001 pour 2000–2004 totalisent 875 273 octets gzip et 43 798 lignes; WTMP est absent sur 197 lignes. Le snapshot du fichier roulant NDBC est conservé séparément (613 068 octets au moment de sa collecte). L’instantané temps réel n’est pas présenté comme une archive historique ni comme une source push.

Les corps OBIS originaux totalisent 1 082 640 124 octets. Avec NOAA historique et snapshot, le total brut rapporté est 1 084 128 465 octets. Les copies, tables et sorties de traitement ne sont pas ajoutées de nouveau à cette mesure. Les manifestes locaux donnent tailles et empreintes. Les 29 jeux sans citation/droits assez renseignés restent dans les sources, mais sont exclus des tables organisées jusqu’à revue.

### 3. Architecture

```text
Historique: OBIS + NDBC archives -> raw local/HDFS -> Hadoop MapReduce / Spark -> Iceberg -> Hive
Live: NDBC rolling text -> polling producer -> Kafka KRaft -> Spark Structured Streaming -> Iceberg
                                      -> Cassandra -> FastAPI -> dashboard
Batch dashboard: tables historiques -> export métrique JSON -> API/dashboard
```

Compose utilise le nom de projet `marinewatch`, réseau `marinewatch-net` et les noms exacts des six volumes historiques comme volumes externes. L’identité Hadoop/Cassandra et le Cluster ID Kafka restent inchangés. Le rapport de migration indique que les anciens conteneurs ont été conservés arrêtés et qu’aucun volume n’a été supprimé.

### 4. Chemin batch et Lakehouse

Les sources OBIS JSON sont conservées telles quelles sous `data/raw` et copiées vers HDFS. Le job Hadoop Streaming final `job_1798293636109_0004` a traité, d’après les traces du rapport, 538 039 lignes d’entrée et produit 9 782 groupes année/nom scientifique; sa sortie HDFS indiquée est 244 860 octets.

Spark batch normalise les occurrences admises et les mesures NOAA, puis écrit les tables Iceberg. Les comptes consignés sont : 263 175 lignes dans `mw.silver.obis_occurrences`, 5 055 agrégats dans `mw.gold.obis_species_year`, 43 798 observations dans `mw.silver.noaa_42001_hourly`, et cinq agrégats annuels WTMP dans `mw.gold.noaa_42001_yearly`. Les données brutes restent la source canonique. La couche Bronze historique est à expliciter davantage; les tables Iceberg attestées pour le batch sont principalement Silver et Gold.

### 5. Chemin Lambda et temps réel

Le producteur sonde `https://www.ndbc.noaa.gov/data/realtime2/42001.txt` à intervalles de cinq minutes. Il initialise le marqueur haut sans publier les observations déjà présentes, puis transmet les horodatages nouveaux vers le topic `noaa-42001-observations`. C’est du polling d’un fichier roulant; la disponibilité de données entre sondages n’est pas garantie.

Spark Structured Streaming parse et valide les événements Kafka. Bronze conserve valeur brute et coordonnées topic/partition/offset. Silver convertit les mesures et déduplique par événement; Gold calcule des fenêtres de 15 minutes et des alertes. Les checkpoints persistent dans HDFS sous `/warehouse/marinewatch/checkpoints/`. Le consommateur Python écrit les observations Cassandra avant de confirmer l’offset; les clés logiques permettent une reprise idempotente en aval.

Les rapports antérieurs donnent 33 lignes Bronze, 32 événements Silver, 20 fenêtres Gold et trois alertes. Après correction du `MERGE`, les mesures sont passées de 37 offsets Bronze à 40; au relevé final de 20:42 UTC, Bronze comptait 40 offsets distincts, Silver 40 IDs distincts, Gold 25 fenêtres et 3 alertes. Kafka et le consumer Cassandra étaient tous deux à l’offset 40 avec lag 0; Cassandra conservait 40 observations. Deux alertes correspondent à des écarts statistiques WTMP et une à une valeur WTMP manquante. Le dernier poll source réussi (20:39 UTC) avait highwater/dernière observation 20:10 UTC, soit environ 32 minutes de retard. Les agrégats historiques de dashboard viennent d’un export métrique batch; le live est servi par Cassandra et l’API.

Un diagnostic avait identifié 59 redémarrages de Structured Streaming dus à la résolution d’une vue temporaire dans les callbacks `foreachBatch`. Le `MERGE` a été corrigé pour employer la session Spark portée par le DataFrame et un nom de vue par table. De 20:17:27 à 20:42 UTC, le conteneur est resté actif environ 25 minutes, dont pendant la suite automatisée; le compteur est resté à zéro redémarrage. Kafka a progressé jusqu’à l’offset 40, Bronze/Silver ont 40 clés distinctes et le lag est nul. Les checkpoints existants sont restés présents. Le compte rendu complet figure dans `reports/final_validation_report.md`.

### 6. Rôle des technologies

| Technologie | Rôle dans MarineWatch |
|---|---|
| HDFS / Hadoop | Stockage distribué et couche d’exécution MapReduce via YARN |
| MapReduce | Agrégation distribuée d’occurrences par année et nom scientifique |
| Hive | Catalogue et accès SQL aux tables Iceberg |
| Spark | Normalisation, agrégations batch et traitement structuré des messages Kafka |
| Iceberg | Tables analytiques et métadonnées transactionnelles pour le Lakehouse |
| Kafka KRaft | Journal persistant d’événements entre producteur et consommateurs |
| Cassandra | Lecture rapide des observations et métriques du chemin live |
| FastAPI / Streamlit | API de service et visualisation des résultats |

La configuration Kafka actuelle est mono-broker. Elle convient aux contrôles fonctionnels consignés mais n’apporte pas la haute disponibilité à trois nœuds du TP3.

### 7. Résultats et validation déjà rapportés

Le rapport de validation existant consigne : tests Compose de configuration, six tests unitaires de livraison Kafka, tests Spark reconnaissant quatre types d’anomalies sur des données de test en mémoire, contrôles API/Kafka/Cassandra/dashboard et requêtes Hive. Dans cet audit, Compose config, API, Kafka, Cassandra, Spark UI, dashboard, HDFS et tables Hive ont été revérifiés en lecture seule. `scripts/test_project.ps1` a été rejoué avec succès : six tests Kafka, quatre types d’alerte, API/Kafka/Cassandra/dashboard et comptes batch Hive. Le test batch n’écrit pas dans les tables persistantes.

### 8. Difficultés et limites

1. Vingt-neuf jeux OBIS sont en attente de revue de citations ou droits et ne sont pas dans les tables analytiques.
2. NDBC temps réel est un fichier roulant interrogé périodiquement; il ne s’agit pas d’un flux push continu.
3. Le broker Kafka unique ne démontre pas la topologie à trois brokers/RF3 d’un des TP.
4. Les exercices précis de TP1 (WordCount Java et analyses Census), TP2 (formats, partition/bucket, Sqoop/PostgreSQL, tests Iceberg), et TP3 (exercices restaurant/orders et réplication Kafka) ne sont pas tous présents. Les traitements du domaine ne les remplacent pas automatiquement.
5. La couche Bronze est explicite pour le flux, mais reste à formaliser pour le batch historique.
6. Cette version de travail du PDF n’intègre pas encore de captures runtime; elles doivent être prises lors d’une répétition et ne peuvent pas être reconstituées à partir de mesures anciennes.

### 9. Conclusion et perspectives

MarineWatch dispose d’un socle de collecte, de batch et de streaming avec données réelles au-dessus du seuil minimum et des contrôles techniques consignés. La plateforme illustre une organisation Lakehouse et des chemins Lambda adaptés au domaine. La conformité académique complète n’est pas encore établie : les exercices TP absents doivent être ajoutés de manière séparée et traçable, une démo doit être répétée, et l’architecture Kafka multi-broker du TP doit être étudiée sans risquer le volume KRaft persistant. Les données scientifiques, leur périmètre et leurs originaux restent inchangés.

### Références

- Cahier des charges Big Data 2026–2027 fourni par l’utilisateur, document DOCX daté du 26-12-2026.
- OBIS API v3, https://api.obis.org/v3/occurrence ; guide d’accès https://manual.obis.org/access ; guide de citation https://manual.obis.org/citing.
- NDBC archives standard met, https://www.ndbc.noaa.gov/data/historical/stdmet/ ; temps réel 42001, https://www.ndbc.noaa.gov/data/realtime2/42001.txt ; descriptions des mesures https://www.ndbc.noaa.gov/faq/measdes.shtml.
- Consignes Big Data de Mariem Zaouali : TP1 https://mariemzaouali.github.io/2024-11-11-bigDataTp1/ ; TP2 https://mariemzaouali.github.io/2026-11-17-bigDataTp2/ ; TP3 https://mariemzaouali.github.io/2026-12-06-bigDataTp3/ ; TP4 https://mariemzaouali.github.io/2025-12-09-bigDataTp4/.
- Preuves locales : `reports/data_acquisition_report.md`, `reports/data_quality_report.md`, `reports/implementation_report.md` et `reports/final_validation_report.md`.

### Addendum de réalisation CDC (26 décembre 2026, 21:55 UTC)

Le batch a été redessiné dans le code de façon additive. Les tables Bronze prévues conservent le contenu binaire des pages OBIS et des archives NOAA compressées. La couche Silver prévoit déduplication, contrôles d’année, de coordonnées et du polygone maritime, exclusion des datasets sans droits/citation satisfaisants, et tables de rejets explicites. La Gold prévoit les agrégats espèces/année, NOAA par année et comptes de qualité. Les noms `*_curated` évitent d’écraser les tables historiques.

Le résumé batch doit être écrit directement dans Cassandra par l’API et lu par le dashboard, sans dépendance à l’export JSON manuel. Le simulateur envoie des événements marqués dans un topic distinct et son consommateur les persiste dans un keyspace Cassandra distinct. L’interface a un rafraîchissement configuré à 10 secondes. Des scripts de contrôle read-only pour les snapshots/time travel et le démarrage à froid isolé sont présents.

Ces éléments décrivent l’implémentation du code, pas un résultat expérimental : le CLI Docker n’était pas exécutable dans la session, aucun test Compose/Spark/API/Cassandra n’a tourné, aucun volume ou table existante n’a été modifié et aucun nouveau compte n’a été mesuré. La tentative de régénération avec Edge headless a échoué avant de créer un nouveau PDF; le fichier PDF du workspace reste identique à la sauvegarde et n’inclut pas cet addendum. Les captures indiquées dans la fiche de démonstration restent à prendre lors d’un test réel.

### Addendum de finalisation — 26 décembre 2026

La révision locale a corrigé l’expression Gold OBIS, maintenu les chemins locaux Spark sous forme `file://`, et raccordé une démonstration Sqoop séparée (PostgreSQL de métadonnées → HDFS → Iceberg Bronze → indicateur Gold). La validation est **statique seulement** : PowerShell parser et Node JavaScript check ont réussi. Docker est inaccessible (`E_ACCESSDENIED` au chemin demandé) et Python n’est pas installé; aucun batch, service, YAML ou test à froid n’a été exécuté dans cette session. L’export PDF par Word COM a aussi échoué en accès refusé. Le PDF présent n’est donc pas à jour et aucune capture actuelle n’a été ajoutée. Les chiffres historiques du rapport proviennent des validations datées précédemment et ne constituent pas une preuve d’exécution de ces modifications.

### Échec Sqoop observé et correctif proposé

Le premier test à froid a effectivement démarré les conteneurs et chargé 109 lignes de métadonnées dans PostgreSQL. Sqoop a généré son JAR Java, mais MapReduce n’a pas trouvé la classe d’entrée `obis_dataset_metadata`; aucun enregistrement n’a été importé. Le service ajoute maintenant le JAR généré au `HADOOP_CLASSPATH`; chaque nouvel essai utilise aussi un chemin HDFS distinct et un upsert PostgreSQL pour éviter de supprimer les résultats d’un essai précédent. Ces modifications restent à retester avant de présenter Sqoop comme fonctionnel.

### Second essai Sqoop

Le nouvel essai a échoué pendant la compilation de la classe générée par Sqoop : les marqueurs null `\N` ont été rendus comme l’échappement Java invalide `\N`. Le script a été corrigé pour repasser deux barres obliques à Sqoop; aucune importation MapReduce n’a eu lieu dans cet essai. La correction reste à valider.

### Validation isolée après correction — 27 décembre 2026

La sortie de `scripts/run_cold_start_test.ps1 -LeaveRunning` confirme finalement l’import Sqoop de 109 lignes, les deux exécutions batch, le serving Cassandra contrôlé par l’API, le dashboard HTTP 200, les événements simulés marqués, la lecture Time Travel et la reprise des services Structured Streaming avec checkpoints HDFS présents. Verdict exact du script : `PASS: cold-start batch, Cassandra serving, marked simulator, Iceberg snapshots, and checkpoint-preserving restart completed.`

Les assertions de qualité affichées mesurent 54 pages Bronze OBIS avec 54 empreintes distinctes, cinq archives Bronze NOAA avec cinq empreintes distinctes, 263 175 occurrences Silver OBIS avec autant d’identifiants distincts, et 43 798 mesures Silver NOAA avec autant d’identifiants distincts. Deux lignes NOAA sont rejetées. Le chemin simulé présente 98 événements distincts et aucun événement non marqué avant la reprise, puis 372 événements distincts et aucun non marqué au contrôle suivant. La vérification Iceberg, en lecture seule, retrouve deux snapshots de 263 175 lignes (IDs `6456509740945658239` et `3897446590713214102`).

La preuve a été transmise sous forme de sortie console; aucune capture réelle n’a été fournie. Le test utilise un projet et des noms de volumes coldstart séparés. Comme les conteneurs apparaissent déjà créés depuis environ une heure, l’extrait ne prouve pas que ces volumes étaient vierges lors de ce dernier essai. Le script comporte aussi une numérotation incohérente (`1/8` à `7/8`, puis `8/9` et `9/9`). Le résultat prouve le verdict de la suite et ses assertions, mais ne doit pas être décrit comme une répétition certifiée depuis un stockage initial vide.

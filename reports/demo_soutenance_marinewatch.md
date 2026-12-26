# Démonstration et préparation de soutenance — MarineWatch

Cette fiche décrit le parcours visé après validation du projet isolé. Les derniers chiffres runtime disponibles (26-12-2026 20:42 UTC) sont historiques. Les nouveaux jobs, l’API batch, le simulateur et le dashboard n’ont pas encore été testés ici; ne les présenter qu’après le test à froid. La cadence de rafraîchissement du dashboard ne change pas la fraîcheur de la source NDBC.

## Déroulé de démonstration (10 minutes)

| Temps | Montrer | Commande / écran | Résultat à expliquer |
|---:|---|---|---|
| 1 min | Problème, périmètre, volume | Rapport d’acquisition; OBIS, polygone du Golfe, 2000–2004, NDBC 42001 | Le relevé historique rapporte 1 084 128 465 octets de sources brutes. Préciser sa date, 26-12-2026, et ne pas le présenter comme mesure refaite aujourd’hui. |
| 1 min | Isolation Compose | `docker volume ls`; `docker compose -p marinewatch ps` | Montrer les six volumes physiques et le réseau. Les volumes de cold start ont des noms différents. Ne jamais exécuter de prune ni `down -v`. |
| 2 min | Bronze/Silver/Gold | `docker compose -p marinewatch exec hive-server /opt/hive/bin/beeline -u 'jdbc:hive2://hive-server:10000/default' --silent=true --showHeader=true -e 'SELECT COUNT(*) FROM bronze.obis_raw_pages; SELECT COUNT(*) FROM bronze.noaa_raw_archives; SELECT COUNT(*) FROM silver.obis_occurrences_curated; SELECT COUNT(*) FROM silver.noaa_42001_hourly_curated;'` | Après test réussi seulement, montrer sources brutes, lignes Silver et motifs de rejet. Aucun nouveau compte n’est disponible avant exécution. |
| 1 min | Cassandra batch et API | `Invoke-RestMethod http://localhost:18001/api/dashboard/analytics` | Indicateurs batch servis depuis Cassandra. Pas d’export JSON manuel dans le parcours. Montrer `updated_at` et provenance. |
| 1 min | Kafka réel et reprise | `Invoke-RestMethod http://localhost:18001/api/noaa/stream-status`; montrer le checkpoint HDFS | Les données réelles viennent du fichier NDBC roulant sondé périodiquement. Les compteurs historiques à 20:42 UTC sont datés. |
| 1 min | Simulateur séparé | `Invoke-RestMethod http://localhost:18001/api/noaa/simulation` | Vérifier `source_type=simulation`, topic simulé et keyspace séparé; ne pas confondre avec les relevés NDBC. |
| 1 min | Dashboard et Time Travel | `http://localhost:18501`; `.\scripts\verify_iceberg_timetravel.ps1` | Montrer le rafraîchissement UI à 10 s et la lecture d’un snapshot passé. Il s’agit de deux propriétés distinctes. |
| 1 min | Limites et conclusion | Rapport final de validation | Dire clairement quelles étapes sont testées, non testées ou bloquées; ne pas annoncer conformité runtime avant les sorties réelles. |

Total : 9 minutes de parcours et 1 minute de questions d’ouverture.

### Contrôles HQL de lecture

Employer le Beeline déjà installé dans le service Hive actif (commande Compose selon le terminal local). Requêtes de lecture uniquement :

```sql
SELECT COUNT(*) FROM silver.obis_occurrences_curated;
SELECT COUNT(*) FROM gold.obis_species_year_curated;
SELECT COUNT(*) FROM silver.noaa_42001_hourly_curated;
SELECT COUNT(*) FROM gold.noaa_42001_yearly_curated;
SELECT COUNT(*) FROM bronze.noaa_kafka_raw_stream;
SELECT COUNT(*) FROM silver.noaa_42001_stream_events;
SELECT COUNT(*) FROM gold.noaa_42001_stream_windows;
SELECT COUNT(*) FROM gold.noaa_42001_wtmp_anomalies;
```

Les nouveaux comptes doivent venir de la sortie du test de cold start et être horodatés dans le rapport. Les seuls comptes historiques cités ailleurs sont datés du 26-12-2026 à 20:42 UTC.

## Questions possibles et réponses

**Pourquoi OBIS et NOAA?** OBIS fournit des occurrences d’espèces avec dates et positions; NOAA NDBC fournit des mesures environnementales océaniques. Leur association permet une analyse descriptive conjointe, sans conclure que le nombre d’occurrences mesure une population.

**Comment la zone a-t-elle été délimitée?** Par un polygone marin côtier GCOOS dérivé d’un contour GSHHS/Natural Earth, simplifié pour la taille de requête, avec exclusion OBIS `ON_LAND`. La géométrie et la requête sont décrites dans le rapport d’acquisition. Les limites et la provenance du polygone doivent être montrées depuis `data/raw/obis/query.json`.

**Que signifie le seuil de 100 Mo?** Les corps sources OBIS mesurent 1 082 640 124 octets, les cinq gzip NOAA 875 273 octets et l’instantané temps réel 613 068 octets, soit 1 084 128 465 octets bruts archivés. Les copies HDFS, tables Iceberg et sorties ne sont pas ajoutées une seconde fois à ce total.

**Pourquoi garder les sources brutes?** Elles permettent de retracer les traitements et de recalculer Silver/Gold; des manifestes conservent taille et hash. Les fichiers originaux ne doivent pas être écrasés par les transformations.

**Pourquoi 29 jeux OBIS sont-ils exclus de Silver?** Les métadonnées n’apportent pas une citation et/ou un droit de réutilisation suffisamment renseigné. Les observations restent dans les bruts; elles ne sont pas intégrées aux tables organisées jusqu’à revue.

**À quoi servent Bronze, Silver et Gold?** Bronze conserve le message Kafka avec topic/partition/offset; Silver valide et normalise les mesures; Gold calcule fenêtres et alertes analytiques. Pour l’historique, les fichiers sources HDFS sont la conservation brute et les tables démontrées actuellement sont surtout Silver/Gold; la couche Bronze batch doit être décrite avec précision.

**Pourquoi Hadoop et Spark?** Hadoop HDFS conserve des données réparties et YARN exécute le job MapReduce. Spark accélère les transformations et agrégations de tables Iceberg; il écrit le résultat consultable par Hive.

**Quel est le rôle de Kafka?** C’est le journal d’événements entre producteur NDBC et traitements/consommateurs. La configuration actuelle persiste les messages mais n’a qu’un broker, donc elle ne démontre pas la réplication ou la tolérance de panne à trois brokers du TP3.

**Est-ce un flux de mesures push?** Non. Le producteur interroge un fichier texte roulant NDBC toutes les cinq minutes et ne publie que les horodatages qu’il n’a pas encore vus. La source peut omettre des mesures entre interrogations; ce n’est pas un flux push sans perte.

**Comment éviter les doublons?** Le producteur suit un horodatage haut; le consommateur Python commit l’offset après écriture Cassandra; les clés logiques Cassandra et les MERGE Iceberg rendent les reprises aval idempotentes. Les checkpoints Structured Streaming gardent la progression des requêtes; il faut les préserver.

**Que représentent les trois alertes?** Deux écarts statistiques WTMP et une valeur WTMP manquante dans les données réelles streamées selon le rapport. Elles signalent un événement ou une qualité de mesure et ne prouvent pas un phénomène écologique.

**Les exercices non demandés par le CDC sont-ils bloquants?** Non. La priorité est la chaîne CDC complète; les TP guident les choix techniques, mais les exercices de restaurants ou Census ne sont pas à recopier dans le produit.

**Pourquoi Sqoop n’est-il pas déjà fait?** Le projet n’a pas de source relationnelle métier/import préexistante; la base PostgreSQL actuelle persiste le metastore. Le TP2 demande néanmoins Sqoop, donc c’est un écart qui doit être traité par un exercice pédagogique isolé et identifié comme tel.

**Que faut-il terminer avant la remise?** Valider les nouvelles tables sur le Compose froid, faire les tests batch/stream/reprise/Cassandra, puis régénérer et relire le PDF, capturer les preuves et produire l’archive propre.

**Pourquoi conserver les noms physiques des volumes tout en retirant `external: true`?** Pour que le projet Compose garde les noms existants; la configuration doit toutefois être validée avant `up`, car le daemon doit confirmer la réutilisation.

**Que contient Bronze batch?** Les octets des pages JSON OBIS et des archives gzip NOAA sont placés dans des tables Iceberg dédiées avant parsing ou filtrage; les fichiers originaux restent inchangés.

**Comment Silver contrôle-t-elle la géographie?** Elle vérifie les bornes de coordonnées et teste chaque point contre l’anneau WKT maritime versionné avec la requête OBIS; les rejets gardent leur raison.

**Comment les doublons sont-ils évités au rerun?** La clé d’observation ou d’archive sert au `MERGE` Iceberg; un rerun met à jour ou laisse la même clé au lieu de rajouter une copie. Cela doit être confirmé par le test froid.

**Les WTMP manquants sont-ils supprimés?** Non. Les lignes datées restent en Silver avec WTMP nul; la Gold compte explicitement les valeurs absentes.

**Pourquoi la Gold n’essaie-t-elle pas de prouver un lien causal entre espèces et température?** Les observations biologiques et les mesures de bouée ont des couvertures et cadences différentes. Les agrégats décrivent une évolution, pas une causalité.

**Comment le dashboard obtient-il le résultat batch?** Le job poste le résumé à l’API qui le conserve dans Cassandra; le dashboard le lit par endpoint. Le fichier JSON manuel n’est plus dans ce chemin.

**Comment la simulation est-elle distinguée?** Par le topic `noaa-42001-simulated`, le marqueur `source_type=simulation` et le keyspace `marinewatch_simulation`; aucune écriture ne vise le topic réel.

**Le rafraîchissement 10 secondes garantit-il des mesures fraîches?** Non. Il rafraîchit l’écran; la source NOAA est un fichier roulant interrogé périodiquement et peut être en retard.

**Que démontre le test à froid?** Dans un projet et des volumes neufs, il doit vérifier démarrage, batch, Cassandra, simulation, snapshots et reprise du streaming. Aucune sortie de ce test n’est encore disponible dans cette session.

**Pourquoi le PDF est-il encore un point bloqué?** Le texte source est modifié, mais l’environnement n’a pas d’interpréteur Python/ReportLab pour régénérer le PDF et les outils de rendu ne vérifient que l’ancien PDF.

## Liste des supports à capturer pendant une répétition

1. `docker compose -p marinewatch ps` et noms/montages des volumes (sans afficher de secrets).
2. HDFS raw OBIS et page web HDFS NameNode.
3. Job MapReduce terminé / compte des groupes et sortie déjà existante.
4. Résultat de requêtes Hive sur tables batch et tables streaming.
5. Spark UI avec job batch/streaming et checkpoint path.
6. Topic et statut Kafka, sans exposer de credentials.
7. Réponse API `/api/summary` et `/api/noaa/live`.
8. Dashboard avec horodatages/source identifiables.
9. Page du rapport d’acquisition montrant volumes et provenance.
10. Page d’audit montrant limites et statut académique exact.
11. Sortie de `docker volume ls` et diff Compose des six volumes, sans secrets.
12. Compteurs Bronze/Silver et motifs de rejet réellement produits par le cold start.
13. Endpoint API Cassandra des indicateurs batch et champ `updated_at`.
14. Topic et payload simulé avec `source_type=simulation`, puis table Cassandra de simulation.
15. Capture de l’interface autour de deux actualisations espacées de 10 secondes.
16. Identifiants et dates de snapshots Iceberg, plus compte lu via snapshot précédent.
17. Sortie de l’arrêt/redémarrage du service streaming avec checkpoints conservés.
18. État final des services de test stoppés et inventaire des volumes de cold start, sans suppression.

# Plan de correction — MarineWatch

## Suivi des fichiers CDC après autorisation (26-12-2026 22:02 UTC)

| Étape | État des fichiers | Test / blocage |
|---|---|---|
| Sauvegarde pré-modification | COPIE FAITE et déplacée hors projet, 152 fichiers / 1 085 808 954 octets | Comparaison des nombres et octets PASS. |
| Compose, six volumes | Modification faite : `external: true` retiré, noms inchangés; comparaison statique à la sauvegarde PASS | `docker compose config` non testé : Docker CLI demandé inaccessible. Aucun conteneur recréé. |
| Bronze / Silver / Gold batch | Pipeline additif écrit, nouvelles tables `*_curated` | Non exécuté; exige test Compose froid et validation des schémas avant toucher le projet persistant. |
| Cassandra batch / dashboard | Route Cassandra et lecteur API ajoutés; export JSON manuel hors de ce chemin | Non testé. |
| Simulateur isolé / rafraîchissement 10 s | Nouveau topic et keyspace séparés; fragment Streamlit 10 s | Non testé. |
| Iceberg Time Travel | Contrôle read-only ajouté | Non testé; table n’existe pas avant le batch froid. |
| Démarrage à froid | Compose et orchestrateur de test générés; volumes neufs | Non testé : Docker indisponible. Aucune commande `up` lancée. |
| PDF / ZIP / démo | Démo 10 min et 25 Q/R; source académique mise à jour; ZIP préliminaire produit (59 entrées, 109 712 octets) | Le PDF reste identique à la copie pré-modification après échec de l’impression Edge. Le ZIP exclut le PDF obsolète et contient `PDF_PENDING.md`; il n’est pas final. |

Les essais et les éventuelles migrations sur les volumes historiques restent suspendus jusqu’à ce que le Compose froid soit validé et que le runtime Docker soit accessible. Aucun changement n’a été appliqué aux tables persistantes.

## Plan CDC prioritaire — validation avant implémentation (26-12-2026 21:21 UTC)

Le dernier CDC est prioritaire sur les exemples des TP. L’audit statique correspondant est dans `reports/audit_final_conformite_marinewatch.md`, addendum daté 21:21 UTC. **Aucune des étapes ci-dessous n’est autorisée à démarrer sans accord de l’utilisateur**, conformément à sa demande d’audit puis validation.

| Ordre | Travail proposé après accord | Préconditions et preuve de sortie | Protection |
|---:|---|---|---|
| 1 | Préparer une copie/branche de travail et inventorier l’état Docker réellement actif | Hashs/manifestes du projet, liste des six volumes physiques et montages, état conteneurs, disponibilité réelle du daemon | Ne toucher ni ne renommer conteneurs/volumes; aucun `down -v`, prune ou suppression. |
| 2 | Reproductibilité Compose: enlever `external: true`, garder les noms explicites | `docker compose config`; démontrer que chaque nom existant est exactement conservé et qu’aucun volume anonyme/nouveau ne remplace les volumes de données | Ne pas démarrer tant que le plan de réutilisation n’est pas validé. La copie de test a ses propres volumes. |
| 3 | Concevoir Bronze batch OBIS/NOAA Iceberg | Schéma fidèle aux JSON NDBC/OBIS et conservation de chaque source; test sur volume/namespace isolé | Création additive; aucun overwrite/`createOrReplace` sur tables historiques avant un accord et une stratégie de migration. |
| 4 | Construire Silver avec typage, déduplication, tests de coordonnées/dates et registre des rejets | Règles explicites et comptes par motif; comparaison avec la source; tests de cas limites | Ne pas filtrer ni supprimer les originaux; aucune donnée non valide perdue sans trace. |
| 5 | Définir les indicateurs Gold de la question métier | Schéma d’indicateurs, période et clés de comparaison; résultats reproductibles | Pas d’inférence causale entre biodiversité et WTMP; documenter différences d’échelle/retard. |
| 6 | Alimenter Cassandra pour Gold batch et streaming; servir via API | Écritures idempotentes et endpoints testés; dashboard sans export JSON manuel | Tables/keyspace dédiés ou évolutions additives; ne pas écraser les données Cassandra existantes. |
| 7 | Ajouter un simulateur explicitement marqué et isolé | Topic/route de simulation distincts, marqueur dans chaque ligne, capture du trajet complet jusqu’au dashboard | Interdiction d’écrire vers le topic NOAA réel ou les tables scientifiques; fixtures synthétiques limitées à ce chemin. |
| 8 | Ajouter refresh dashboard à 10 secondes | Test de rendu/API et observation de l’horodatage; mesure simple de charge | Ne pas masquer l’âge réel de la donnée NDBC. |
| 9 | Démontrer snapshots/Time Travel | Lecture snapshots et requête temporelle en read-only; test rollback uniquement sur table de lab | Aucun rollback sur `mw.*` ou tables scientifiques. |
| 10 | Décider Kafka RF3 à partir d’une mesure de ressources | Mémoire libre/allocation Docker au moment du test; topologie additive si ressource suffisante | Ne pas reconfigurer le Cluster ID/volume/topic existant. Si charge insuffisante, conserver RF1 et justifier. |
| 11 | Tests à froid et de reprise dans un Compose séparé | Commandes, logs, compteurs, HDFS/Iceberg/Cassandra et preuve d’arrêt/reprise | Volumes/ports/cluster names propres; aucune liaison aux données en production. |
| 12 | Rapport PDF, démo 10 min, captures et ZIP de remise | Captures prises par l’utilisateur ou lors d’une session disponible; manifeste ZIP inspecté | Ne pas fabriquer les captures; exclure caches, `state/tmp/warehouse` et gros fichiers demandés. |

### Point d’arrêt

Le CDC n’est pas entièrement conforme selon l’audit statique. Avant toute modification fonctionnelle, veuillez valider ce plan (ou préciser les étapes à retirer/réordonner). Jusqu’à cet accord, seuls l’audit et la documentation du plan sont considérés comme faits.

Ce plan suit `reports/audit_final_conformite_marinewatch.md`. Le périmètre scientifique reste fixe : OBIS 2000–2004 dans le polygone marin du golfe du Mexique, NDBC 42001. Les données brutes, six volumes physiques, anciens conteneurs arrêtés, identifiants de cluster et checkpoints sont protégés. Toute opération runtime utilise exclusivement Compose `marinewatch`; aucun `down -v`, prune ou réinitialisation.

## Corrections déjà réalisées pendant cette finalisation

| Correction | Fichier / preuve | Résultat |
|---|---|---|
| Audit TP et plan établis sans modification runtime en Phase 1 | `reports/audit_final_conformite_marinewatch.md`, ce document | Verdict explicite : projet incomplet, avec exercices manquants recensés. |
| Faux paragraphes disant que les TP n’avaient pas été fournis corrigés | `reports/implementation_report.md`, `reports/final_validation_report.md` | Sqoop/PostgreSQL est désormais décrit comme exigence TP2 manquante, pas comme N/A. |
| Structured Streaming redémarrait sur `TABLE_OR_VIEW_NOT_FOUND`; résolution de la vue temporaire rendue cohérente avec la session du DataFrame | `jobs/streaming/noaa_structured_streaming.py`; logs/runtime dans validation finale | Après environ 25 minutes, 40/40 offsets Bronze et 40/40 IDs Silver distincts, Kafka et consumer à 40/lag 0, 25 fenêtres et 3 alertes; compteur de redémarrages à zéro depuis le lancement corrigé; checkpoints conservés. |
| Rapport académique, PDF de travail, scénario de démonstration et Q/R produits | `reports/rapport_academique_marinewatch.md`, PDF correspondant, `reports/demo_soutenance_marinewatch.md` | PDF de trois pages rendu et relu visuellement; les captures runtime et répétition orale restent à faire. |
| État Docker et volumes recontrôlés en lecture seule | `reports/final_validation_report.md` | 17 conteneurs du projet actifs, anciens conteneurs arrêtés conservés, six noms de volumes existants remappés, Compose valide. |

## P0 — blocages pour une remise académique crédible

| Problème démontré | Exigence | Fichiers / livrables concernés | Solution | Risque | Test de validation |
|---|---|---|---|---|---|
| Le rapport PDF de travail n’inclut pas encore de captures runtime | Cahier des charges : rapport détaillé, résultats, illustrations et références | `reports/rapport_academique_marinewatch.md`, `.pdf`, `reports/demo_soutenance_marinewatch.md` | Ajouter des captures prises pendant une répétition autorisée et réexporter le PDF | Captures obsolètes ou chiffres présentés sans provenance | Contrôler chaque capture contre l’état daté et relire le rendu de toutes les pages |
| Le scénario n’a pas encore été répété à l’oral | Cahier des charges : démonstration/soutenance | `reports/demo_soutenance_marinewatch.md` | Répéter le parcours et actualiser les étapes si l’état des services a évolué | Dépendance au réseau, fraîcheur NDBC et temps de démarrage | Répétition chronométrée; vérifier les pages et commandes de lecture |
| Tests runtime et service ont été diagnostiqués, mais la suite complète n’a pas été relancée | Validation de la plateforme et reproductibilité | `scripts/test_project.ps1`, `reports/final_validation_report.md` | Rejouer les contrôles automatisés et capturer les sorties lors d’une fenêtre de validation; éviter les tests qui modifient des données | Charge de ressources; les tests peuvent démarrer de nouveaux jobs si leur script le fait | Revue read-only du script avant exécution puis noter précisément commandes et sorties |

## P1 — exercices obligatoires absents ou insuffisamment prouvés

| Problème démontré | Exigence | Fichiers concernés (cibles possibles) | Solution | Risque | Test de validation |
|---|---|---|---|---|---|
| TP1 WordCount Java/Maven et Census Income absents | TP1 : exécutions local et Hadoop, combiner/NumPair, analyses requises | `tp-labs/tp1/` (nouveau sous-répertoire isolé), rapport d’exécution | Obtenir les données/sources officielles du TP; ajouter un exercice autonome. Le job OBIS reste séparé et ne sert pas de substitut documentaire | Données non accessibles ou charge mémoire; confusion entre données d’exercice et scientifiques | Résultats local vs Hadoop équivalents, logs de soumission et sorties observées; répertoire et provenance listés |
| TP2 formats TextFile/Parquet/ORC, gestion tables, partition/bucket, Sqoop/PostgreSQL absents | TP2 manipulations obligatoires, notamment import Sqoop | `tp-labs/tp2/`, Compose seulement si diagnostic prouve un manque | Utiliser les CSV officiels dans une base pédagogique séparée; fournir les tables et requêtes exactes. Ne pas réutiliser Hive metastore comme source métier. Vérifier image/outils Sqoop existants avant toute modification | Une nouvelle source/stack SQL peut consommer mémoire; noms/ports en conflit; pas d’écrasement de `metastore_db` | Mesurer DDL, lignes importées, format, EXPLAIN, partition/bucket; contrôler que toutes les tables MarineWatch restent inchangées |
| TP2 Iceberg snapshots, Time Travel, rollback et évolution non prouvés | TP2 exercices snapshots/ACID | Un schéma Iceberg de laboratoire isolé, scripts SQL et preuve | Exécuter les lectures snapshot/time-travel sur table existante en read-only; réaliser rollback seulement sur table TP dédiée non scientifique | Rollback d’une table canonique ferait perdre des écritures visibles | Vérifier snapshots avant/après; test de rollback sur table labo et résultat attendu; aucune action sur `mw.*` |
| TP3 exercises RDD/DataFrame, tables restaurants/orders, producer/consumer groups absents | TP3 exercices batch et streaming | `tp-labs/tp3/`, éventuellement nouveaux jobs dédiés | Implémenter selon jeux et commandes officielles dans espace de laboratoire, sans détourner le flux NOAA | Jeux TP manquants; duplication de services interdite par la mission | Requêtes agrégées vs sorties attendues du TP, partitions/offsets/groupes constatés |
| Kafka KRaft single broker incompatible avec quorum 3/RF3 du TP3 | TP3 prescrit trois nœuds, RF3/min ISR2 | `docker-compose.yml` et volumes/config Kafka (uniquement après étude dédiée) | Ne pas convertir le cluster présent à l’aveugle. D’abord examiner les possibilités d’une migration additive et réversible qui ne duplique pas les services et conserve volume/cluster ID; sinon inscrire cette partie comme bloquée et demander une décision avant changement | **Élevé :** modification du quorum/metadata KRaft sur volume existant peut rendre Kafka indisponible ou affecter offsets/messages | Test sur environnement isolé et sauvegarde contrôlée documentée; validation cluster ID, topics, offsets, producteurs/consommateurs et retour arrière. Aucun test destructif sur l’instance courante |
| Batch et speed ne sont pas présentés dans un seul parcours Serving | TP4 et couche Serving du cahier des charges | `services/api/app.py`, `services/dashboard/app.py`, documentation seulement si besoin démontré | D’abord préparer une démonstration montrant côte à côte inventaire/agrégats batch et observations/alertes live; ne modifier l’API que si l’écart est confirmé et le contrat reste additif | Afficher données d’âges/provenances différents comme synchrones | Comparer chiffres dashboard à tables et endpoint API; afficher timestamp, source et fraîcheur |

## P2 — amélioration importante et limites documentaires

| Problème démontré | Exigence | Fichiers concernés | Solution | Risque | Test de validation |
|---|---|---|---|---|---|
| 29 jeux OBIS sans citation/droits suffisants exclus de Silver/Gold | Traçabilité et réutilisation licite des sources | `reports/obis_dataset_review_required.csv`, métadonnées dataset et règles transformation | Revue manuelle des licences/citations; garder les bruts et règles de sélection explicites | Intégration de données dont droits/citation sont incertains | Vérifier chaque métadonnée et citer dataset; comptes nouveaux séparés; ne jamais remplacer les sources brutes |
| Bronze historique est moins explicite que Bronze streaming | Lakehouse Bronze/Silver/Gold | HDFS brut, `jobs/spark_batch.py`, documentation | Documenter précisément le brut HDFS/OBIS/NOAA en Bronze ou matérialiser une table additive après preuve de besoin; conserver les originaux | Reprocessus écrivant sur tables existantes | Comparer provenance, comptages, hashes et compatibilité schema; destination/versionnement isolés |
| Méthode et références TP mal attribuées dans les anciens rapports | Rapport et reproductibilité | `reports/implementation_report.md`, `reports/final_validation_report.md` | Corriger les passages affirmant que les TPs n’étaient pas fournis, insérer URLs exactes et statut de preuve | Historique de rapports contradictoires | Recherche textuelle de l’ancienne affirmation et revue de chaque lien |

## P3 — amélioration facultative

| Problème | Solution | Fichiers possibles | Risque | Validation |
|---|---|---|---|---|
| Visibilité opérationnelle continue non centralisée | Ajouter un tableau d’état et des alertes seulement si une exigence de cours le demande | Documentation API/dashboard; outil de supervision à décider ensuite | Ressources supplémentaires et nouveau composant non nécessaire | Pas de changement requis pour la remise minimale; vérifier charge et provenance si adopté |

## Ordre d’exécution proposé

1. Finaliser documents d’audit et plan; corriger les assertions documentaires manifestement obsolètes.
2. Produire la fiche de démonstration et questions/réponses en s’appuyant sur les résultats déjà attestés.
3. Rédiger la source du rapport académique puis exporter le PDF et le contrôler.
4. Dans les espaces `tp-labs/`, intégrer les jeux officiels accessibles et les exercices TP1/TP2/TP3 qui n’altèrent pas les données du projet.
5. N’envisager une modification Kafka KRaft qu’après une étude de migration à risque faible; ne jamais réinitialiser le volume existant.
6. Rejouer les validations de lecture et contrôles de service depuis un shell où Docker est autorisé. Mettre à jour `reports/final_validation_report.md` sans effacer les traces de migration existantes.

**Critère de sortie :** chaque affirmation de conformité renvoie à un artefact et à un test daté; les limites restantes, dont toute incompatibilité Kafka multi-broker, sont déclarées clairement.

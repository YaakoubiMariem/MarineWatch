# TP1 — Hadoop, MapReduce et YARN

## Correspondance des exercices

1. Démarrer/inspecter NameNode, DataNode, ResourceManager et NodeManager avec `docker compose -p marinewatch --profile mapreduce ps`.
2. Les manipulations du sujet demandent le fichier `purchases.txt` dans HDFS (listage, aperçu et lecture). Le fichier de cours n’est pas présent; ne pas le remplacer par des données inventées.
3. Le projet `wordcount-java/` fournit les sources Java/Maven du WordCount avec mapper, combiner et reducer, et des commandes de lancement local/Hadoop. Le test d’intégration attend le fichier officiel du cours.
4. `census/` fournit un job réutilisable pour calculer les heures hebdomadaires moyennes par état civil ou niveau d’étude. `NumPair` transporte somme + nombre; le combiner additionne ces paires avant le reducer. Les fichiers officiels du cours ne sont pas présents.

## Données et provenance

- **Non fourni localement :** `purchases.txt`, fourni avec le laboratoire Hadoop.
- **Non fourni localement :** le Census Income du cours. Le jeu UCI Adult constitue la référence publique du jeu Adult/Census Income : [UCI Machine Learning Repository — Adult](https://archive.ics.uci.edu/dataset/2/adult). Il faut conserver les fichiers originaux (`adult.data`, `adult.test`) sans modifier les enregistrements et enregistrer leur URL/hash dans le manifeste du TP avant l’exécution.
- Les fichiers sont à placer sous `tp-labs/tp1/data/`. Aucun contenu de remplacement n’est créé.

## WordCount Java/Maven

Depuis PowerShell :

```powershell
Set-Location tp-labs/tp1/wordcount-java
mvn -o package
```

Si Maven hors ligne indique une dépendance Hadoop 3.2.1 absente, ne pas changer la dépendance pour masquer le problème. Le TP exige cette version; la compilation Maven reste alors bloquée jusqu’à disponibilité du cache ou accès au dépôt officiel Maven.

Local (après placement du fichier officiel) :

```powershell
$input = (Resolve-Path ..\data\purchases.txt).Path
$output = Join-Path $env:TEMP 'marinewatch-tp1-wordcount-local'
if (Test-Path $output) { throw "Output already exists: $output" }
java -cp target\wordcount-java-1.0.0.jar org.marinewatch.tp1.WordCount $input $output
Get-Content (Join-Path $output 'part-r-00000') -TotalCount 20
```

Hadoop (après vérification du binaire et du fichier officiel) :

```powershell
$docker = Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\resources\bin\docker.exe'
& $docker compose -p marinewatch --profile mapreduce exec namenode hdfs dfs -mkdir -p /tp-labs/tp1/input
& $docker compose -p marinewatch --profile mapreduce exec namenode hdfs dfs -put /opt/marinewatch/tp-labs/tp1/data/purchases.txt /tp-labs/tp1/input/
& $docker compose -p marinewatch --profile mapreduce exec resourcemanager bash -lc 'hadoop jar /opt/marinewatch/tp-labs/tp1/wordcount-java/target/wordcount-java-1.0.0.jar org.marinewatch.tp1.WordCount /tp-labs/tp1/input/purchases.txt /tp-labs/tp1/output/wordcount'
```

Le chemin `/opt/marinewatch/tp-labs` n’est actuellement pas monté dans les conteneurs; ne pas lancer cette commande tant que le jar et le fichier officiel ne sont pas copiés explicitement dans l’espace HDFS TP. Les sorties TP sont sous `/tp-labs/tp1`, séparées de `/marinewatch`.

## Census Income

Construire avec Maven, puis exécuter en deux modes avec le même fichier officiel. Les lignes malformées sont comptées sous un compteur Hadoop; aucune ligne n’est silencieusement inventée. Le code accepte les colonnes UCI Adult : index 5 `marital-status`, index 3 `education`, index 12 `hours-per-week`. Le statut final dépend du jeu exact demandé dans le TP, qui n’est pas inclus dans le dépôt.

```text
CensusIncomeAverage <input> <output> marital-status
CensusIncomeAverage <input> <output> education
```

## Preuves

À inscrire après réception du fichier officiel : SHA-256/taille du fichier, commande locale, commande YARN, ID de job, compte de lignes/groupes, comparaison des résultats, et chemins de sortie. Actuellement, seul le code source est ajouté; aucune exécution de WordCount/Census avec données officielles n’est revendiquée.

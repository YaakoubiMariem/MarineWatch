# TP3 — Spark, Kafka et Iceberg

Ce laboratoire ne publie rien dans le topic scientifique `noaa-42001-observations`. Les datasets `orders` et `restaurants` du cours sont absents localement; les jobs acceptent leurs chemins en arguments et n’incluent aucune ligne de démonstration inventée.

## Spark RDD / DataFrame

`restaurant_orders.py` charge les CSV de cours avec schéma inféré, calcule le chiffre d’affaires par ville et les trois meilleures villes. Il montre le même calcul par RDD et DataFrame. Les noms de colonnes sont détectés parmi `city`/`name` et `quantity`/`price`; vérifier le schéma officiel avant lancement. Le job est implémenté mais non exécuté faute des CSV officiels.

## Kafka KRaft séparé à trois brokers

`docker-compose.yml` définit trois brokers KRaft, réplication 3, min ISR 2 et un Cluster ID distinct. Le projet Compose `marinewatch-tp3-kafka`, les volumes `marinewatch_tp3_kafka1/2/3`, le réseau `marinewatch-tp3-net` et les noms de conteneurs sont propres au lab. Aucun port hôte n’est publié. Ne pas démarrer le cluster tant que l’usage mémoire/CPU n’a pas été réévalué : le poste exécute déjà plusieurs projets Docker. La configuration peut être validée statiquement avec `docker compose -f tp-labs/tp3/docker-compose.yml -p marinewatch-tp3-kafka config`.

Les opérations de topics, producteurs, groupes, lag et rebalancing doivent être faites uniquement sur ce cluster après démarrage autorisé et disponibilité des ressources. Le cluster KRaft persistant MarineWatch n’est ni modifié ni migré.

## Streaming

`orders_streaming.py` lit JSON depuis le Kafka pédagogique, regroupe des événements en fenêtres de 30 secondes et écrit dans une table `lab3.orders_stream` avec checkpoint sous `tp-labs/tp3/checkpoints`. Les options doivent pointer vers le cluster pédagogique et un catalogue de lab isolé. Pas d’exécution ici : le dataset et les dépendances Iceberg/catégorie Spark ne sont pas vérifiés.

## État

Code et topologie préparés; pas de tests runtime TP3 revendiqués. Les contrôles scientifiques MarineWatch historiques sont datés dans les rapports, pas présentés comme actuels.

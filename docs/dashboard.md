# Dashboard MarineWatch

L’interface Streamlit (`services/dashboard/app.py`) consomme les routes FastAPI et utilise `st.fragment(run_every=10)` pour actualiser l’interface toutes les dix secondes. Elle lit les résultats batch depuis Cassandra via `/api/dashboard/analytics`, et les observations réelles et fenêtres streaming depuis les endpoints Cassandra correspondants. Si le service de données est indisponible, elle signale l’indisponibilité au lieu de remplir l’écran avec des nombres fictifs.

Sections :

- vue générale : occurrences Silver, espèces distinctes, lignes NOAA, alertes statistiques, état Kafka et heure d’écriture batch;
- biodiversité : observations et espèces par année, 15 espèces les plus observées, carte en cellules d’un degré calculée depuis toutes les coordonnées Silver;
- environnement : min/max/moyenne WTMP historique, courbe quotidienne 2000–2004, mesures Kafka récentes;
- alertes WTMP : type, température, moyenne glissante, Z-score, date;
- streaming réel : dernière mesure, dernier offset Cassandra confirmé, nombre cumulé traité, état producteur, fenêtres terminées;
- bac à sable simulé : événements identifiés explicitement, lus depuis Cassandra séparée.

## Serving batch via Cassandra

Le job Spark envoie son résumé à `POST /internal/batch/indicators`; l’API écrit une ligne idempotente dans `marinewatch.batch_indicators`. Le dashboard utilise ensuite `GET /api/dashboard/analytics`. L’ancien script `export_dashboard_metrics.ps1` est conservé, mais n’appartient plus au chemin de serving.

## Simulation isolée

Le profil Compose `simulation` publie uniquement dans `noaa-42001-simulated`. Le consommateur dédié vérifie les marqueurs `source_type=simulation` et `simulated=true`, puis écrit sous `marinewatch_simulation.noaa_events`. Un second Spark Structured Streaming possède des checkpoints isolés et écrit sous `mw.simulation.*`; fenêtres et alertes passent par l’API vers des tables Cassandra distinctes. Le dashboard lit `/api/noaa/simulation`, `/api/noaa/simulation/windows` et `/api/noaa/simulation/alerts`. Ces messages ne sont jamais écrits dans le topic scientifique.

Les nouvelles routes et leur persistance n’ont pas encore été testées en runtime faute d’accès Docker dans la session de modification.

## Accès et vérification

```powershell
Start-Process 'http://localhost:18501'
Invoke-RestMethod http://localhost:18001/api/dashboard/analytics
Invoke-RestMethod http://localhost:18001/api/noaa/stream-status
```

Le flux NDBC est roulant et interrogé périodiquement. L’interface décrit les dernières observations effectivement vues et ne garantit pas l’exhaustivité des relevés entre deux sondages.

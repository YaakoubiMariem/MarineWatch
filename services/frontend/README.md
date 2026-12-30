# MarineWatch · Frontend React

Nouvelle interface de MarineWatch (page d'accueil + dashboard). Elle remplace l'affichage de
`services/dashboard` (Streamlit) sans toucher aux traitements : elle lit uniquement les
endpoints `GET /api/...` existants de `services/api/app.py`.

## Lancer avec Docker Compose

Ajoutez ce service dans votre `docker-compose.yml` (adaptez `api` si votre service FastAPI
porte un autre nom) :

```yaml
  frontend:
    build: ./services/frontend
    environment:
      API_UPSTREAM: http://api:8000   # adresse interne de FastAPI
    ports:
      - "8080:80"
    depends_on:
      - api
```

Puis `docker compose up -d --build frontend` et ouvrez http://localhost:8080.

Nginx sert l'application React et redirige `/api/...` vers FastAPI
(`nginx/default.conf.template`). Les routes `/internal/...` ne sont pas exposées.

## Lancer en développement

```bash
npm install
MARINEWATCH_API_URL=http://localhost:18001 npm run dev   # http://localhost:5173
```

## Pages

| Page | Endpoint(s) utilisés |
| --- | --- |
| Vue générale | `/api/summary`, `/api/dashboard/analytics`, `/api/noaa/stream-status`, `/api/noaa/anomalies` |
| Biodiversité OBIS | `/api/dashboard/analytics` (`obis`) |
| Environnement NOAA | `/api/dashboard/analytics` (`noaa`), `/api/noaa/archive` |
| Streaming Kafka | `/api/noaa/stream-status`, `/api/noaa/live` |
| Anomalies WTMP | `/api/noaa/anomalies` |
| Fenêtres statistiques | `/api/noaa/window-metrics` |
| Bac à sable simulé | `/api/noaa/simulation` |
| Qualité des données | `/api/dashboard/analytics` (`quality`), `/api/summary` |

## Règles d'affichage

- Rafraîchissement automatique toutes les 10 secondes (`REFRESH_MS` dans `src/api.ts`), avec pause et bouton « Actualiser ».
- Aucune valeur de remplacement : une donnée absente, une erreur HTTP, un délai dépassé ou
  `available: false` affichent « Indisponible » avec le détail renvoyé par l'API.
- Les valeurs NDBC manquantes (`MM`) ne sont jamais converties en 0.
- La simulation est isolée dans sa propre page, avec un style distinct.
- Le fond de carte vient d'OpenStreetMap : le navigateur doit avoir accès à Internet pour l'afficher
  (les cercles de données s'affichent même sans fond).

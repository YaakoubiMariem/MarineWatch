# Rapport d’acquisition des données — MarineWatch

Date d’acquisition : 2026-12-26. Les périmètres validés sont restés inchangés : OBIS 2000–2004, polygone marin du golfe du Mexique, station NOAA/NDBC 42001.

## Bilan

- OBIS : **538 039 occurrences**, 54 pages API; 538 039 UUID uniques, aucun doublon détecté.
- Corps JSON OBIS non modifiés archivés : **1 082 640 124 octets**.
- NOAA historique 42001 : cinq gzip, **875 273 octets** au total.
- NOAA temps réel 42001 : instantané texte **613 068 octets**.
- Volume brut de données d’observation réellement acquis : **1 084 128 465 octets** (environ 1,01 Gio). Le seuil obligatoire de 100 Mo est atteint.
- 109 identifiants de datasets OBIS observés; métadonnées récupérées pour les 109. 107 exposent un champ de droits/licence, 81 un champ de citation et 33 un identifiant de citation. 29 datasets exigent une revue avant intégration; détail dans reports/obis_dataset_review_required.csv.

## OBIS

Source : [API officielle OBIS v3](https://api.obis.org/v3/occurrence). Filtre : `startdate=2000-01-01`, `enddate=2004-12-31`, géométrie WKT du polygone marin GCOOS, `exclude=ON_LAND`. La couche source est [GCOOS Gulf of Mexico Region, FeatureServer couche 4](https://services1.arcgis.com/qr14biwnHA6Vis6l/arcgis/rest/services/GoM_Region_GSHHS/FeatureServer/4); c’est le polygone Gulf of Mexico 1:10m dérivé de Natural Earth, classé Ocean. Son anneau extérieur a été simplifié Ramer–Douglas–Peucker à 0,05 degré pour rester sous la limite de requête; le contrôle OBIS exclut les points marqués ON_LAND.

La pagination documentée par l’OpenAPI OBIS utilise `after=<UUID>` et `size=10000`. Les pages 1 à 53 contiennent chacune 10 000 occurrences; la page 54 en contient 8 039. Le script compare le total annoncé à chaque réponse, refuse les UUID répétés, écrit les corps API JSON originaux et produit un manifeste de taille et SHA-256 pour chaque page. Le contrôle local a relu les 54 fichiers, vérifié leurs SHA-256, recompté les lignes et confirmé les identifiants uniques.

Fichiers :

- Données brutes : data/raw/obis/api_pages/page_0001.json à page_0054.json.
- Manifeste : data/raw/obis/manifest.csv.
- Requête et provenance : data/raw/obis/query.json.
- Métadonnées dataset : data/raw/obis/dataset_metadata.json.
- Pilote préalable (100 lignes, 146 817 octets) : preflight/OBIS_pilot_occurrences.csv.

Tous les 538 039 enregistrements ont `date_year` entre 2000 et 2004. 24 valeurs `eventDate` sont des intervalles commençant avant 2000 et une se termine après 2004; elles restent incluses car elles chevauchent la fenêtre selon les filtres de date OBIS, et leurs dates sources sont conservées intactes. Les comptes par `date_year`, champs essentiels manquants et jeux à revoir figurent dans reports/data_quality_report.md.

Les bruts ont été acquis même lorsque des métadonnées sont incomplètes afin de respecter le périmètre demandé. Les 29 datasets signalés ne doivent pas être transformés en Silver/Gold avant validation de leurs droits et citations. Voir les [règles de citation OBIS](https://manual.obis.org/citing) et le [manuel d’accès](https://manual.obis.org/access).

## NOAA/NDBC 42001 historique

Source : [index NDBC standard met](https://www.ndbc.noaa.gov/data/historical/stdmet/). Les fichiers gzip enregistrés sont conservés sans transformation dans data/raw/noaa/historical/.

| Fichier | Octets exacts | Lignes | WTMP manquant |
|---|---:|---:|---:|
| 42001h2000.txt.gz | 175 393 | 8 784 | 72 |
| 42001h2001.txt.gz | 176 329 | 8 760 | 21 |
| 42001h2002.txt.gz | 178 348 | 8 760 | 28 |
| 42001h2003.txt.gz | 167 997 | 8 736 | 65 |
| 42001h2004.txt.gz | 177 206 | 8 758 | 11 |
| **Total** | **875 273** | **43 798** | **197** |

En-têtes observés : `YYYY MM DD hh WD WSPD GST WVHT DPD APD MWD BAR ATMP WTMP DEWP VIS TIDE`. Les valeurs WTMP `999.0` sont manquantes. `WTMP` est la température de surface de la mer; voir les [définitions NDBC](https://www.ndbc.noaa.gov/faq/measdes.shtml). Les six fichiers NOAA conservés ont un manifeste distinct avec leur source directe, leurs octets exacts et leur SHA-256 dans `data/raw/noaa/manifest.csv`.

## NOAA/NDBC 42001 temps réel

Un instantané du fichier officiel [42001.txt](https://www.ndbc.noaa.gov/data/realtime2/42001.txt) est conservé dans data/raw/noaa/realtime/42001.txt. Taille exacte au moment de l’acquisition : **613 068 octets**, 6 520 lignes mesurées, 5 990 WTMP présents et 530 `MM`. Les dates présentes vont du 2026-11-11 00:00 au 2026-12-26 12:20.

En-tête observé : `#YY MM DD hh mm WDIR WSPD GST WVHT DPD APD MWD PRES ATMP WTMP DEWP VIS PTDY TIDE`. C’est un fichier texte à séparateurs blancs avec sentinelle `MM`. Un producteur peut le sonder périodiquement, émettre seulement les nouveaux horodatages YY/MM/DD/hh/mm et dédupliquer sur cette clé. Ce fichier roulant de 45 jours n’est pas une API push; aucune relecture historique ne sera présentée comme un flux de capteur direct.

## Commandes de reproduction

Depuis PowerShell, à la racine du projet :

```powershell
.\scripts\acquire_obis.ps1
.\scripts\validate_acquisition.ps1
```

Le script d’acquisition refuse d’écraser data/raw/obis si ce dossier contient déjà des fichiers. Les sources et octets originaux restent conservés.

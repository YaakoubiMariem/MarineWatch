# Rapport de qualité des données — MarineWatch

Contrôle local des réponses OBIS archivées et des fichiers NOAA conservés. Les enregistrements n’ont pas été transformés dans ce contrôle.

## OBIS

- Total attendu et relu : 538039; UUID uniques : 538039; doublons : 0.
- Pages vérifiées : 54; toutes tailles et empreintes SHA-256 correspondent au manifeste.
- Identifiants de datasets observés : 109; métadonnées récupérées : 109.
- date_year OBIS réellement lu : 2000–2004; distribution basée sur l’année normalisée fournie par OBIS.
- EventDate d’intervalle commençant avant 2000 : 24; se terminant après 2004 : 1. Ces événements chevauchent la fenêtre selon le filtre OBIS; les valeurs EventDate originales sont conservées sans retouche.
- Enregistrements portant encore le drapeau ON_LAND : 0 (requête exclut ce drapeau).
- Datasets avec droits/licence déclarés : 107; citations renseignées : 81; identifiants de citation : 33.
- Datasets à revoir avant toute intégration : 29. Liste : reports/obis_dataset_review_required.csv. Les bruts restent conservés; les jeux sans droits ou citation ne sont pas intégrés à Silver/Gold avant résolution.

### Distribution temporelle

| Année | Occurrences |
|---:|---:|
| 2000 | 143884 |
| 2001 | 99815 |
| 2002 | 85319 |
| 2003 | 80976 |
| 2004 | 128045 |

### Valeurs absentes dans les champs essentiels

| Champ | Manquantes | Présentes |
|---|---:|---:|
| `eventDate` | 0 | 538039 |
| `decimalLatitude` | 0 | 538039 |
| `decimalLongitude` | 0 | 538039 |
| `scientificName` | 0 | 538039 |
| `basisOfRecord` | 0 | 538039 |
| `dataset_id` | 0 | 538039 |
| `depth` | 157704 | 380335 |
| `license` | 326441 | 211598 |

## NOAA NDBC

Les tailles sont les octets des fichiers enregistrés. `MM` et les sentinelles `999`/`999.0` sont manquants pour WTMP dans les archives; `MM` est manquant dans le temps réel.

| Fichier | Octets | Lignes | WTMP présent | WTMP manquant | Colonnes |
|---|---:|---:|---:|---:|---|
| `42001h2000.txt.gz` | 175393 | 8784 | 8712 | 72 | YYYY, MM, DD, hh, WD, WSPD, GST, WVHT, DPD, APD, MWD, BAR, ATMP, WTMP, DEWP, VIS, TIDE |
| `42001h2001.txt.gz` | 176329 | 8760 | 8739 | 21 | YYYY, MM, DD, hh, WD, WSPD, GST, WVHT, DPD, APD, MWD, BAR, ATMP, WTMP, DEWP, VIS, TIDE |
| `42001h2002.txt.gz` | 178348 | 8760 | 8732 | 28 | YYYY, MM, DD, hh, WD, WSPD, GST, WVHT, DPD, APD, MWD, BAR, ATMP, WTMP, DEWP, VIS, TIDE |
| `42001h2003.txt.gz` | 167997 | 8736 | 8671 | 65 | YYYY, MM, DD, hh, WD, WSPD, GST, WVHT, DPD, APD, MWD, BAR, ATMP, WTMP, DEWP, VIS, TIDE |
| `42001h2004.txt.gz` | 177206 | 8758 | 8747 | 11 | YYYY, MM, DD, hh, WD, WSPD, GST, WVHT, DPD, APD, MWD, BAR, ATMP, WTMP, DEWP, VIS, TIDE |
| `realtime/42001.txt` | 613068 | 6520 | 5990 | 530 | YY, MM, DD, hh, mm, WDIR, WSPD, GST, WVHT, DPD, APD, MWD, PRES, ATMP, WTMP, DEWP, VIS, PTDY, TIDE |

## Seuil de volume

OBIS API JSON original : 1082640124 octets. NOAA historique et instantané temps réel : 1488341 octets. Total réellement acquis : 1084128465 octets. Le seuil de 100 Mo est atteint par les données réelles.

Le relevé NDBC le plus récent couvre du 2026-11-11 00:00 au 2026-12-26 12:20; WTMP est présent sur 5 990 observations.

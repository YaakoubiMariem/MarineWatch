# Préflight final MarineWatch

> **Mise à jour finale après acquisition et traitements :** le préflight historique ci-dessous précède l’autorisation d’acquisition. Les mesures actuelles le remplacent pour le volume : 538 039 occurrences OBIS archivées, 1 082 640 124 octets de réponses OBIS, 875 273 octets de gzip NOAA historiques et un instantané temps réel de 613 068 octets, soit **1 084 128 465 octets bruts réels**. Le seuil de 100 Mo est atteint. Les résultats de pipeline et limites actuels sont dans [reports/implementation_report.md](reports/implementation_report.md); les détails source restent dans [reports/data_acquisition_report.md](reports/data_acquisition_report.md).

Date des vérifications : 2026-12-26. Périmètre conservé : OBIS 2000–2004 dans le golfe du Mexique; NDBC 42001; architecture Lakehouse + Lambda. Aucun pipeline n’a été développé et aucune archive source n’a été supprimée. Les cinq archives NOAA et le fichier temps réel ont été lus en mémoire pour mesurer/inspecter leurs contenus; seul le pilote OBIS a été écrit dans `preflight/`.

## Résumé décisionnel

- **Occurrences OBIS : 538 039** pour la requête documentée ci-dessous, avec exclusion du drapeau `ON_LAND`.
- **Pilote OBIS : 100 lignes, 154 colonnes, 146 817 octets** (`preflight/OBIS_pilot_occurrences.csv`). Export issu de l’API OBIS v3 avec champs par défaut, donc la largeur n’est pas identique à la sortie Mapper qui peut exposer jusqu’à 225 champs.
- **Archives NOAA 2000–2004 : 875 273 octets gzip** au total. WTMP est présent dans les cinq en-têtes et est non manquant sur 43 601 des 43 798 lignes.
- **Fichier NOAA temps réel vérifié : 612 692 octets**, texte délimité par espaces, 6 516 lignes observées au moment du contrôle; WTMP est renseigné dans 5 987 lignes et manquant dans 530.
- Fichiers de données réellement mesurés dans ce préflight (pilote + cinq archives + un instantané temps réel) : **1 634 782 octets**, soit environ 1,56 Mio. **Le seuil de 100 Mo n’est pas atteint par les données effectivement mesurées/téléchargées**; le jeu complet OBIS n’a pas été exporté.
- Extrapolation indicative uniquement : le pilote fait environ 1 468 octets/ligne; appliquée aux 538 039 occurrences, elle donnerait environ 790 Mo de CSV. Ce calcul n’est pas une mesure du jeu complet et ne garantit pas son volume final.

## 1. OBIS

### Polygone, erreur 400 et comptage

Provenance : [GCOOS Gulf of Mexico Region, FeatureServer](https://services1.arcgis.com/qr14biwnHA6Vis6l/arcgis/rest/services/GoM_Region_GSHHS/FeatureServer), couche 4 « Gulf of Mexico 1:10m ». La géométrie est une entité `Polygon` classée `Ocean`, dérivée du fond Natural Earth à l’échelle 1:10m; ce n’est pas une enveloppe rectangulaire et le service précise que ses limites servent à l’analyse SIG, pas à définir une frontière officielle.

L’anneau extérieur a été simplifié par Ramer–Douglas–Peucker avec une tolérance de 0,05 degré; les coordonnées source étaient exposées à 0,01 degré. La requête ajoute `exclude=ON_LAND`, le contrôle de qualité OBIS pour les localisations identifiées sur terre. Le polygone simplifié est le contour côtier de calcul; le filtre OBIS écarte les points portant le drapeau terrestre.

Requête : [OBIS API v3 — occurrence](https://api.obis.org/v3/occurrence). Paramètres : `startdate=2000-01-01`, `enddate=2004-12-31`, géométrie WKT `POLYGON`, `exclude=ON_LAND`, `size=0`. Résultat retourné : **538 039**.

Cause observée de l’ancien HTTP 400 : le même anneau simplifié à une tolérance de 0,03 degré produisait 620 sommets et une URL de 10 535 caractères; OBIS retournait HTTP 400 avec un corps vide. À 0,05 degré, le polygone de 380 sommets et l’URL de 6 503 caractères réussissent, renvoyant 538 039. La réduction de géométrie résout donc le rejet. Le corps vide ne permet pas de distinguer une limite d’URL d’une limite de complexité interne; les mesures montrent néanmoins que l’échec suit la complexité/longueur de la requête, pas une syntaxe WKT invalide.

### Pilote et qualité

Pilote API officiel, limité à 100 résultats de cette requête. Les valeurs par défaut de l’API renvoient 154 colonnes. CSV UTF-8 sans BOM, CRLF : **146 817 octets**. Les 100 lignes ont `eventDate`, latitude, longitude, `scientificName`, `basisOfRecord` et `id` renseignés. Dans l’échantillon : `occurrenceID` manquant pour 10 lignes; `depth` manquant pour 28; `datasetName` manquant pour 33; `license` manquant pour 60. Les autres colonnes ont une complétude variable; le fichier `preflight/OBIS_pilot_column_missingness.json` donne la présence et le nombre de valeurs vides pour chacune des 154 colonnes, et le CSV conserve les champs vides.

23 identifiants de jeux sont présents dans le pilote. Métadonnées récupérées pour les 23 : 18 ont un champ citation renseigné, 5 ont ce champ vide. Droits déclarés : 14 jeux CC0 1.0, 8 jeux CC BY 4.0 (libellés source légèrement différents), 1 champ de droits vide. La citation générale OBIS et les métadonnées source sont consignées dans `preflight/OBIS_pilot_citations_licences.md`. Avant l’usage final, les cinq jeux sans citation renseignée doivent être vérifiés sur leur page source. OBIS demande de citer chaque jeu utilisé et OBIS en général; les conditions propres à chaque jeu s’appliquent.

Artefacts créés :

- `preflight/OBIS_pilot_occurrences.csv` — 100 lignes, 154 colonnes, 146 817 octets.
- `preflight/OBIS_pilot_query.json` — dates, provenance, tolérance, exclusion, URL et total de la requête.
- `preflight/OBIS_pilot_dataset_metadata.json` — métadonnées de licence/citation des 23 jeux distincts.
- `preflight/OBIS_pilot_column_missingness.json` — complétude des 154 colonnes du pilote.
- `preflight/OBIS_pilot_citations_licences.md` — synthèse lisible des citations et droits.

Le Mapper sait exporter un CSV `Occurrence.csv` avec les données aplaties et ajoute `query.json` ainsi qu’un HTML de citations. Le pilote ici est un export CSV de l’API officielle, pas un export UI Mapper; il ne prétend pas mesurer la taille de la sortie Mapper complète. Sources : [manuel OBIS sur l’accès et le Mapper](https://manual.obis.org/access), [citation des jeux OBIS](https://manual.obis.org/citing), [qualité et drapeaux OBIS](https://manual.obis.org/dataquality.html).

## 2. NOAA NDBC

Les octets gzip ont été obtenus par HTTP puis décompressés en mémoire pour inspecter les en-têtes et les valeurs. Aucun fichier NOAA n’a été conservé dans le projet.

| Fichier | Taille gzip exacte (octets) | Lignes de mesure | WTMP renseigné | En-tête réellement observé |
|---|---:|---:|---:|---|
| `42001h2000.txt.gz` | 175 393 | 8 784 | 8 712 | YYYY MM DD hh WD WSPD GST WVHT DPD APD MWD BAR ATMP WTMP DEWP VIS TIDE |
| `42001h2001.txt.gz` | 176 329 | 8 760 | 8 739 | idem |
| `42001h2002.txt.gz` | 178 348 | 8 760 | 8 732 | idem |
| `42001h2003.txt.gz` | 167 997 | 8 736 | 8 671 | idem |
| `42001h2004.txt.gz` | 177 206 | 8 758 | 8 747 | idem |
| **Total** | **875 273** | **43 798** | **43 601** | — |

Les mesures historiques utilisent `WD` et `BAR`; le fichier temps réel utilise `WDIR` et `PRES`. Les archives ont des valeurs manquantes et 2004 contient 26 lignes de moins qu’une année bissextile complète. NDBC décrit `WTMP` comme la température de surface de la mer. [Index historique officiel](https://www.ndbc.noaa.gov/data/historical/stdmet/), [définition des mesures](https://www.ndbc.noaa.gov/faq/measdes.shtml).

Le fichier [temps réel 42001.txt](https://www.ndbc.noaa.gov/data/realtime2/42001.txt) mesurait 612 692 octets et présentait un en-tête `#YY MM DD hh mm WDIR WSPD GST WVHT DPD APD MWD PRES ATMP WTMP DEWP VIS PTDY TIDE`. Première observation : `2026-12-26 11:40`; dernière : `2026-11-11 00:00`. Il s’agit d’un texte à colonnes séparées par espaces, avec `MM` pour les valeurs manquantes. Ce format convient à une lecture par producteur Kafka en surveillant les nouveaux horodatages et en dédupliquant sur YY/MM/DD/hh/mm; aucun producteur n’a été développé ou lancé. [Accès NDBC temps réel](https://www.ndbc.noaa.gov/faq/rt_data_access.shtml).

## 3. Docker Desktop et Docker CLI

- `docker.exe` : `C:\Users\USER\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`, 44 895 152 octets, version 29.9.3.
- `docker-compose.exe` : même dossier, 34 845 104 octets; `docker-compose version` retourne 5.7.0.
- Le dossier est présent dans le `PATH` lors du contrôle avec accès local complet. `Get-Command docker` résout vers ce binaire.
- `docker version` confirme le client 29.9.3 et le serveur Docker Desktop/Engine 29.9.3. Le moteur répond; le contexte courant est `desktop-linux`.
- Le chemin standard `C:\Program Files\Docker\Docker\resources\bin` ne contient pas ces exécutables pour cette installation utilisateur.

Le diagnostic précédent d’absence provenait de l’environnement d’exécution restreint, qui ne pouvait pas lire le dossier `AppData` et retournait « commande introuvable ». Avec les droits d’inspection locaux, le CLI et Compose sont présents et le moteur est actif. Aucune réparation ni réinstallation n’est nécessaire d’après ce test. Si une autre console Windows ne résout toujours pas `docker`, fermer puis rouvrir cette console; vérifier qu’elle hérite du `PATH` utilisateur contenant le dossier ci-dessus. Aucun conteneur, volume ou image n’a été inspecté par une commande destructive ou modifié.

## 4. Seuil de 100 Mo et sources complémentaires

**Statut : seuil non atteint par les fichiers réellement mesurés dans ce préflight.** Le total observé est 1 634 782 octets pour le petit pilote OBIS, les cinq gzip NOAA et un instantané temps réel. Le volume de l’export complet OBIS n’a pas été acquis, donc il ne peut pas être compté comme volume brut réel présent.

L’extrapolation simple du pilote est environ 790 Mo pour 538 039 lignes, mais elle repose sur 100 lignes et sur la largeur de l’API, et reste une estimation. Elle indique que le périmètre pourrait dépasser 100 Mo; elle ne constitue pas une confirmation mesurée. Les sources complémentaires à examiner, sans les télécharger maintenant, sont les autres années historiques de la même station 42001 dans l’index NDBC, ou les exports OBIS Mapper avec plus d’extensions si le pilote de base final est insuffisant. Le périmètre géographique, temporel et la station restent inchangés.

## Conclusion

Le filtrage OBIS fonctionne avec le polygone GCOOS simplifié et l’exclusion `ON_LAND`; le compte de la requête est 538 039. Les cinq archives NOAA et WTMP sont vérifiés, le fichier temps réel est compatible avec une lecture Kafka, et Docker CLI/Compose/Engine fonctionnent. Le seuil de 100 Mo n’est **pas confirmé par les données effectivement mesurées**, car seul un CSV pilote OBIS a été exporté. Le rapport et les fichiers pilotes sont prêts; l’acquisition complète reste en attente d’autorisation.

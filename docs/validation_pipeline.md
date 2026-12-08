# Validation fonctionnelle du pipeline ETL

## 1. Collecte des données — collecte.py

- Date du test : 07/12/2026.
- Disponibilité des quatre fichiers sources et de référence : conforme.
- Réutilisation des fichiers locaux : conforme.
- Téléchargements inutiles : aucun.
- Erreurs d'exécution : aucune.

**Interprétation :** le script détecte correctement les fichiers existants et évite leur téléchargement lorsqu'ils sont déjà disponibles.

**Décision :** test local validé. Le téléchargement distant reste à tester.

## 2. Préparation ANFR — anfr_preparation.py

- Date du test : 07/12/2026.
- Durée d'exécution : 22 secondes.
- Dimensions initiales : (786135, 23).
- Dimensions finales : (719392, 12).
- Lignes supprimées : 66 743.
- Colonnes supprimées : 11.
- Doublons métiers : 0.
- Valeurs manquantes finales : 0.
- Contrôles validés : 23/23.

**Interprétation :** la préparation automatisée respecte les règles métiers, les transformations et les types cibles définis dans le notebook initial. Aucune anomalie n'a été détectée par les contrôles exécutés.

**Test de non-régression :** identité complète des valeurs, des types et de la structure avec le Parquet intermédiaire, après réinitialisation des index.

**Décision :** tests fonctionnel et de non-régression validés.

## 3. Préparation ARCEP QoS — qos_preparation.py

- Date du test : 07/12/2026.
- Durée d'exécution : 12 secondes.
- Dimensions initiales : (338823, 101).
- Dimensions finales : (338823, 16).
- Lignes supprimées : 0.
- Colonnes supprimées : 85, dont 70 entièrement vides.
- Couples MCC/MNC 0/0 traités : 51.
- Autres écarts MCC/MNC conservés : 1 352.
- Débits DL nuls conservés : 1 212.
- Débits UL nuls conservés : 572.
- Doublons métiers : 0.
- Contrôles validés : 17/17.

**Interprétation :** la préparation automatisée respecte les règles métiers, préserve l'intégralité des mesures, les valeurs manquantes attendues et les débits égaux à zéro. Les types et la structure sont conformes au notebook initial.

**Test de non-régression :** identité complète des valeurs, des types et de la structure avec le Parquet intermédiaire.

**Décision :** tests fonctionnel et de non-régression validés.


## 4. Préparation Geo — geo_preparation.py

- Date du test : 07/12/2026.
- Durée d'exécution : 1 minute 29 secondes.
- Dimensions initiales : (34746, 10).
- Dimensions finales : (34746, 9).
- Communes supprimées : 0.
- Départements : 96.
- Régions : 13.
- Communes sans habitants conservées : 6.
- Population totale : 66 165 815 habitants.
- Superficie totale : 548 966,4803 km².
- Valeurs manquantes finales : 0.
- Doublons métiers : 0.
- Doublons géométriques : 0.
- CRS : EPSG:4326.
- Contrôles initiaux : 9/9.
- Contrôles qualité finaux : 5/5.
- Contrôles de conservation : 6/6.
- Total des contrôles validés : 20/20.

**Interprétation :** la préparation automatisée respecte les règles métiers et préserve l'intégralité des communes métropolitaines, leurs attributs administratifs, leurs populations et leurs géométries. La conversion des superficies en km² est conforme.

**Test de non-régression :** identité complète des valeurs, des types, de la structure, des géométries et du CRS avec le GeoParquet intermédiaire, après réinitialisation des index.

**Décision :** tests fonctionnel et de non-régression validés.


## 5. Harmonisation intersources — harmonisation_intersources.py

- Date du test : 07/12/2026.
- Durée d'exécution : 3 minutes 23 secondes.
- Dimensions finales ANFR : (719392, 13).
- Dimensions finales ARCEP QoS : (338823, 17).
- Dimensions finales API Geo : (34746, 9).
- Lignes supprimées : 0.

### Harmonisation administrative

- Arrondissements ANFR harmonisés : 32 597 lignes.
- Anciens codes INSEE résolus : 41/41.
- Lignes ANFR harmonisées via le référentiel complémentaire : 1 141.
- Lignes QoS harmonisées via le référentiel complémentaire : 160.
- Codes INSEE ambigus ou non résolus : 0.
- Correspondance administrative finale : 100 %.

### Cohérence spatiale

| Statut | ANFR | ARCEP QoS |
|---|---:|---:|
| Concordant | 715 319 | 332 181 |
| Micro-écart | 3 768 | 1 859 |
| Écart intermédiaire | 165 | 2 409 |
| Écart majeur | 6 | 2 334 |
| Aucune commune identifiée | 134 | 40 |
| Taux de concordance | 99,4338 % | 98,0397 % |

### Validation des exports

| Fichier | Dimensions | Taille (Mo) |
|---|---|---:|
| anfr_site_clean.csv | (719392, 13) | 91,30 |
| arcep_qos_clean.csv | (338823, 17) | 39,64 |
| geo_communes_clean.csv | (34746, 8) | 2,31 |
| geo_contours_clean.parquet | (34746, 2) | 202,06 |
| **Total** | | **335,31** |

### Bilan des contrôles qualité

- Compatibilité intersources : 7/7.
- Référentiel complémentaire : 7/7.
- Harmonisation administrative : 6/6.
- Contrôle qualité final : 13/13.
- Validation post-export : 14/14.
- Total des contrôles validés : 47/47.

**Interprétation :** l'harmonisation automatisée respecte les règles métiers définies dans le notebook initial. L'intégrité référentielle est assurée, les écarts spatiaux sont qualifiés sans suppression de données et les quatre fichiers exportés respectent les critères de qualité attendus.

**Test de non-régression :** identité complète des données des trois fichiers CSV, des données géographiques du GeoParquet et du CRS avec les fichiers de référence issus du notebook initial. Les cinq comparaisons sont conformes (5/5).

**Décision :** tests fonctionnel (47/47 contrôles) et de non-régression validés.


## 6. Test d'intégration local — pipeline.py (Phase 1)

- Date du test : 07/12/2026.
- Mode d'exécution : --local.
- Durée totale : 5 min 52,20 s.
- Sources locales disponibles : 4/4.
- Téléchargements distants : 0.
- Préparation ANFR : 23/23 contrôles.
- Préparation ARCEP QoS : 17/17 contrôles.
- Préparation API Geo : 20/20 contrôles.
- Harmonisation et exports : 47/47 contrôles.
- Total des contrôles validés : 107/107.
- Fichiers définitifs validés : 4/4.
- Volume total exporté : 335,31 Mo.
- Erreurs d'exécution : 0.

**Interprétation :** l'orchestration automatique des cinq scripts, la transmission des DataFrames en mémoire, les contrôles qualité et la génération des fichiers définitifs sont conformes aux résultats attendus.

**Décision :** test d'intégration local validé.

**Validation restante :** téléchargement distant des sources dans un environnement de test séparé.


## 7. Test de collecte distante — collecte.py

- Date du test : 07/12/2026.
- Téléchargement ANFR : validé.
- Téléchargement ARCEP QoS : validé.
- Téléchargement du référentiel auxiliaire : validé.
- Téléchargement national des contours géographiques : échec HTTP 502.
- Téléchargement départemental des contours (département 13) : HTTP 200, 119 communes.
- Réutilisation des fichiers locaux : validée.
- Gestion des erreurs HTTP : validée.
- Sources originales préservées.

**Interprétation :** les tests suggèrent une limitation liée à la volumétrie de la requête nationale des contours géographiques.

**Piste d'amélioration :** collecte départementale suivie d'une consolidation des résultats.

**Décision :** collecte distante partiellement validée (3/4 fichiers). Limitation non bloquante pour le pipeline en mode local.
# Validation fonctionnelle du pipeline ETL

## 1. Collecte des données — collecte.py

- Date du test : 07/12/2026.
- Disponibilité des quatre fichiers sources et de référence : conforme.
- Réutilisation des fichiers locaux : conforme.
- Téléchargements inutiles : aucun.
- Erreurs d'exécution : aucune.

**Interprétation :** le script détecte correctement les fichiers existants et évite leur téléchargement lorsqu'ils sont déjà disponibles.

**Décision :** test local validé. Les résultats du test de collecte distante sont présentés en section 7.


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
- Débits DL égaux à zéro conservés : 1 212.
- Débits UL égaux à zéro conservés : 572.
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

### 5.1. Harmonisation administrative

- Arrondissements ANFR harmonisés : 32 597 lignes.
- Anciens codes INSEE résolus : 41/41.
- Lignes ANFR harmonisées via le référentiel complémentaire : 1 141.
- Lignes QoS harmonisées via le référentiel complémentaire : 160.
- Codes INSEE ambigus ou non résolus : 0.
- Correspondance administrative finale : 100 %.

### 5.2. Cohérence spatiale

| Statut | ANFR | ARCEP QoS |
|---|---:|---:|
| Concordant | 715 319 | 332 181 |
| Micro-écart | 3 768 | 1 859 |
| Écart intermédiaire | 165 | 2 409 |
| Écart majeur | 6 | 2 334 |
| Aucune commune identifiée | 134 | 40 |
| Taux de concordance | 99,4338 % | 98,0397 % |

### 5.3. Validation des exports

| Fichier | Dimensions | Taille (Mo) |
|---|---|---:|
| anfr_site_clean.csv | (719392, 13) | 91,30 |
| arcep_qos_clean.csv | (338823, 17) | 39,64 |
| geo_communes_clean.csv | (34746, 8) | 2,31 |
| geo_contours_clean.parquet | (34746, 2) | 202,06 |
| **Total** | | **335,31** |

### 5.4. Bilan des contrôles qualité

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
- Mode d'exécution : `--local`.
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


## 7. Test de collecte distante — collecte.py

### 7.1. Résultats du test de collecte distante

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

### 7.2. Test de non-régression du 09/12/2026

- Correctif : normalisation des codes postaux ANFR sur cinq caractères.
- Exécution du pipeline ETL en mode local.
- Contrôles qualité finaux ANFR : 6/6.
- Ensemble des contrôles qualité finaux : 43/43.
- Conservation des dimensions des quatre fichiers exportés.
- Durée d'exécution : 5 min 41,20 s.

**Décision :** pipeline validé, aucune régression détectée par les contrôles existants.


## 8. Validation de la phase MySQL

### 8.1. Vérification des domaines de validité des contraintes CHECK

- Date : 09/12/2026.
- Support de test : notebook temporaire `test_pipeline.ipynb`, utilisé lors de la validation puis archivé hors du dépôt.
- Données utilisées : les trois fichiers CSV validés de `data/processed`.
- Objectif : vérifier la compatibilité des données préparées avec les contraintes CHECK proposées dans le script `sql/creation_tables.sql`.

| Contrôle | Résultat obtenu | Statut |
|---|---|---|
| Population et superficie | Population positive ou nulle et superficie strictement positive | Conforme |
| Opérateurs ANFR et ARCEP | Quatre opérateurs conformes | Conforme |
| Générations ANFR | 2G, 3G, 4G et 5G | Conforme |
| Statuts opérationnels ANFR | Deux modalités conformes | Conforme |
| Codes postaux ANFR | Aucun format invalide | Conforme |
| Coordonnées ANFR et ARCEP | Bornes géographiques respectées | Conforme |
| Statuts de cohérence spatiale | Cinq modalités conformes | Conforme |
| Protocoles ARCEP | Cinq modalités conformes | Conforme |
| Situations ARCEP | Trois modalités conformes | Conforme |
| Zones ARCEP | Quatre modalités conformes | Conforme |
| MCC et MNC | Formats conformes et valeurs manquantes autorisées | Conforme |
| Débits DL et UL | Valeurs positives ou nulles | Conforme |
| RSRP et RSRQ | Domaines de validité respectés | Conforme |
| Heures de mesure | Bornes horaires respectées | Conforme |

**Conclusion :** les domaines observés dans les données préparées sont compatibles avec les contraintes CHECK proposées. Aucune modification du script SQL n'est nécessaire sur ce point.

### 8.2. Validation de la connexion Python–MySQL

| Contrôle | Résultat attendu | Résultat obtenu | Statut |
|---|---|---|---|
| Connexion SQLAlchemy | Connexion réussie | Connexion réussie | Conforme |
| Base de données | reseaux_mobiles_db | reseaux_mobiles_db | Conforme |
| Compte MySQL | reseaux_mobiles_user@localhost | reseaux_mobiles_user@localhost | Conforme |

La connexion utilise les paramètres du fichier `.env`, chargé automatiquement par le module `scripts/connexion_mysql.py`.

### 8.3. Validation structurelle et fonctionnelle MySQL

| Contrôle | Résultat | Statut |
|---|---|---|
| Création automatisée des tables depuis Python | 3 tables créées | Conforme |
| Validation structurelle selon le MPD | 23/23 contrôles réussis | Conforme |
| Insertions valides | 5/5 | Conforme |
| Rejets attendus des opérations invalides | 14/14 | Conforme |
| Contrôle après ROLLBACK | 3 tables vides | Conforme |

**Bilan :** 43/43 contrôles structurels et fonctionnels réussis, dont 23 contrôles structurels et 20 contrôles fonctionnels.

La validation structurelle est intégrée au pipeline automatisé. Les tests fonctionnels sont réalisés ponctuellement lors de la validation du schéma ou de sa modification.

### 8.4. Validation des contrôles qualité pré-injection MySQL

Les contrôles pré-injection vérifient la compatibilité des données préparées avec le MPD avant leur intégration dans MySQL.

| Contrôle | Statut |
|---|---|
| Correspondance des colonnes avec le MPD | Conforme |
| Conversion et compatibilité des types SQL | Conforme |
| Nullabilité après conversion | Conforme |
| Unicité des clés primaires après conversion | Conforme |
| Intégrité référentielle | Conforme |
| Domaines numériques après conversion | Conforme |

**Volumes validés :**

| Table | Nombre de lignes | Nombre de colonnes |
|---|---:|---:|
| geo_communes | 34 746 | 8 |
| anfr_site | 719 392 | 13 |
| arcep_qos | 338 823 | 17 |
| **Total** | **1 092 961** | **38** |

**Bilan :** 6/6 catégories de contrôles validées dans le notebook de test, sans suppression de données.

Les contrôles sont intégrés à `scripts/pipeline.py` en mode bloquant. Toute anomalie entraîne l'arrêt du pipeline avant l'injection.


## 9. Validation globale du pipeline ETL — Phases 1 et 2

### 9.1. Conditions d'exécution

- Date d'exécution : 10/12/2026.
- Commande : `python scripts/pipeline.py --local`.
- Mode : utilisation des sources locales.
- Heure de début : 07:13:38.
- Heure de fin : 07:26:19.
- Durée totale : 12 min 40,47 s.
- État initial des tables MySQL : tables vides.
- Erreurs d'exécution : 0.

### 9.2. Synthèse des contrôles

| Contrôle | Résultat | Statut |
|---|---:|---|
| Contrôles qualité finaux ANFR | 6/6 | Conforme |
| Contrôles qualité finaux ARCEP QoS | 5/5 | Conforme |
| Contrôles qualité finaux API Geo | 5/5 | Conforme |
| Contrôles qualité finaux intersources | 13/13 | Conforme |
| Validation des exports | 14/14 | Conforme |
| **Bilan des contrôles qualité finaux – Phase 1** | **43/43** | **Conforme** |
| Validation structurelle MySQL | 23/23 | Conforme |
| Contrôles pré-injection | 6/6 catégories | Conforme |
| Contrôles post-injection | 16/16 | Conforme |
| Transaction MySQL | COMMIT | Conforme |

Les 43 contrôles de la phase 1 correspondent aux contrôles qualité finaux et à la validation des exports. Ils ne représentent pas l'ensemble des contrôles intermédiaires exécutés pendant cette phase.

### 9.3. Volumes intégrés dans MySQL

| Table | Nombre de lignes | Nombre d'attributs |
|---|---:|---:|
| geo_communes | 34 746 | 8 |
| anfr_site | 719 392 | 13 |
| arcep_qos | 338 823 | 17 |
| **Total** | **1 092 961** | **38** |

Les données ont été injectées par lots de 5 000 lignes, sans perte de lignes et dans le respect des contraintes d'intégrité référentielle.

Les contrôles post-injection ont confirmé la conformité des volumes, des valeurs manquantes autorisées et des agrégats de contrôle.

### 9.4. Bilan

Les étapes 1 à 9 du pipeline ETL ont été exécutées avec succès.

La suppression des anciennes données, l'injection et les contrôles post-injection sont regroupés dans une transaction unique garantissant la validation ou l'annulation de l'ensemble des modifications.

La transaction MySQL a été validée par COMMIT.

Le mécanisme de réinjection est intégré au pipeline. Le test global du 10/12/2026 a été réalisé sur des tables initialement vides.

L'historique des exécutions est conservé dans `logs/pipeline.log`.

La limitation identifiée lors du téléchargement distant des contours géographiques reste non bloquante pour l'exécution en mode local.

**Statut : phases 1 et 2 validées sur les sources locales.**
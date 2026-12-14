# API REST - Réseaux mobiles en France métropolitaine

## 1. Présentation

L'API REST met à disposition les KPI territoriaux et les données de localisation des supports radiomobiles issus de la base MySQL afin d'alimenter le tableau de bord Power BI.

![Synthèse de la documentation technique de l'API REST](../docs/images/synthese_api_rest.png)

*Synthèse de l'architecture, des choix techniques, de la sécurité, des routes REST et des performances de l'API. Les temps totaux sont mesurés côté client, conversion JSON comprise. Les volumes GZip correspondent au cumul des trois routes de consultation.*

## 2. Choix techniques et justifications

| Technologie ou approche | Justification |
| --- | --- |
| FastAPI | Développer une API REST avec validation automatique des paramètres et documentation interactive Swagger. |
| Uvicorn | Exécuter un serveur ASGI compatible avec FastAPI. |
| SQLAlchemy et PyMySQL | Réutiliser le module de connexion MySQL développé pour le pipeline ETL. |
| Vues SQL | Centraliser les calculs des KPI et garantir leur cohérence entre les différentes étapes du projet. |
| Cache en mémoire | Éviter les interrogations répétées de MySQL et réduire les temps de consultation. |
| Format JSON | Faciliter l'échange et l'intégration des données dans Power BI. |
| Compression GZip | Réduire les volumes de données transférés. |
| Authentification par clé API | Restreindre l'accès aux données aux clients autorisés. |
| Compte MySQL en lecture seule | Appliquer le principe du moindre privilège et protéger l'intégrité de la base de données. |
| Power BI en mode Import | Exploiter les données sans sollicitation permanente de l'API. |

## 3. Architecture de l'API

### 3.1. Organisation des modules

| Fichier | Responsabilité |
| --- | --- |
| `scripts/connexion_mysql.py` | Gestion centralisée des connexions MySQL selon les profils ETL et API. |
| `api/base.py` | Connexion MySQL en lecture seule et exécution des requêtes SQL. |
| `api/cache.py` | Chargement des vues SQL en mémoire et filtrage des données. |
| `api/main.py` | Gestion du cycle de vie de l'API, authentification, définition des routes, validation des paramètres et compression GZip. |
| `api/serveur.py` | Démarrage, arrêt et journalisation du serveur Uvicorn. |
| `notebooks/api.ipynb` | Initialisation, orchestration et validation de l'API. |

### 3.2. Flux de données et authentification

![Architecture et authentification de l'API REST](../docs/images/architecture_authentification_api.png)

*Figure 1 — Architecture de l'API REST, chargement initial des données et authentification des requêtes HTTP.*

L'API exploite trois vues SQL :

| Vue SQL | Contenu | Dimensions |
| --- | --- | ---: |
| `vue_kpi_departements` | KPI départementaux | 96 × 33 |
| `vue_kpi_communes` | KPI communaux | 34 746 × 35 |
| `vue_sites_radio` | Localisation des supports physiques distincts | 65 754 × 5 |

Les trois vues SQL sont chargées en mémoire au démarrage de l'API via le mécanisme `lifespan` de FastAPI.

Les consultations suivantes exploitent exclusivement le cache, sans recalcul des KPI ni interrogation supplémentaire de MySQL.

## 4. Sécurité

### 4.1. Séparation des comptes MySQL

![Séparation des comptes et profils MySQL](../docs/images/separation_comptes_mysql.png)

*Figure 2 — Séparation des responsabilités et des privilèges MySQL entre l'administrateur, le pipeline ETL et l'API.*

| Compte | Utilisation | Privilèges |
| --- | --- | --- |
| Administrateur | Administration de MySQL et gestion des comptes | Administration |
| `reseaux_mobiles_user` | Pipeline ETL et analyses EDA | CREATE, REFERENCES, INDEX, SELECT, INSERT, UPDATE, DELETE, ALTER |
| `reseaux_mobiles_api` | Consultation des données par FastAPI | SELECT uniquement sur les trois vues SQL et leurs tables sources |

Les droits de lecture sur les tables sources sont nécessaires en raison de l'utilisation de `SQL SECURITY INVOKER` dans les vues SQL.

La séparation des comptes permet de protéger la base de données tout en conservant les privilèges nécessaires au fonctionnement du pipeline ETL.

### 4.2. Authentification

Chaque requête vers une route métier doit transmettre une clé API valide dans l'en-tête HTTP `X-API-Key`.

Toute clé absente ou incorrecte entraîne un refus d'accès avec un statut HTTP 401.

La documentation Swagger et le schéma OpenAPI restent accessibles sans authentification dans l'environnement local.

### 4.3. Protection des informations sensibles

Les identifiants MySQL et la clé API sont conservés dans le fichier `.env`, exclu du versionnement par `.gitignore`.

L'API ne propose aucune route permettant la création, la modification ou la suppression des données.

### 4.4. Données personnelles

L'API expose uniquement des KPI territoriaux agrégés et des données de localisation des supports radiomobiles issues de sources ouvertes.

Elle n'expose aucune donnée nominative d'abonné ni aucune mesure individuelle de qualité de service.

## 5. Routes REST

| Méthode | Route | Paramètres | Réponse |
| --- | --- | --- | --- |
| GET | `/` | Aucun | Message d'accueil. |
| GET | `/health` | Aucun | État de l'API, du cache et volumes disponibles. |
| GET | `/departements` | Filtres territoriaux et KPI | Liste des KPI départementaux. |
| GET | `/departements/{code}` | Code département | KPI du département demandé. |
| GET | `/communes` | Filtres territoriaux et KPI | Liste des KPI communaux. |
| GET | `/communes/{code}` | Code INSEE | KPI de la commune demandée. |
| GET | `/sites` | Code département et/ou code INSEE | Liste des supports radiomobiles et leurs coordonnées. |

### 5.1. Filtres disponibles

| Paramètre | Routes concernées |
| --- | --- |
| `code_departement` | `/departements`, `/communes`, `/sites` |
| `code_insee` | `/sites` |
| `categorie_densite_population` | `/departements`, `/communes` |
| `categorie_habitants_par_site` | `/departements`, `/communes` |
| `categorie_debit_dl_median` | `/departements`, `/communes` |
| `categorie_debit_ul_median` | `/departements`, `/communes` |
| `statut_rsrp_dl` | `/departements`, `/communes` |
| `statut_rsrq_dl` | `/departements`, `/communes` |
| `statut_rsrp_ul` | `/departements`, `/communes` |
| `statut_rsrq_ul` | `/departements`, `/communes` |

Les paramètres ci-dessus permettent de filtrer les résultats retournés par l'API. Les routes `/departements` et `/communes` exposent l'ensemble des colonnes de leurs vues SQL respectives, notamment les valeurs numériques des KPI principaux et complémentaires, leurs catégories et les indicateurs radio associés.

### 5.2. Exemples de consultation

| Requête | Résultat |
| --- | --- |
| `/departements/13` | KPI des Bouches-du-Rhône. |
| `/communes?code_departement=13` | KPI des communes des Bouches-du-Rhône. |
| `/communes/13055` | KPI de Marseille. |
| `/sites?code_insee=13055` | Localisation des supports radiomobiles de Marseille. |

Ces requêtes nécessitent une clé API valide.

## 6. Gestion des erreurs HTTP

| Code HTTP | Signification |
| --- | --- |
| 200 | Requête réussie. |
| 401 | Clé API absente ou incorrecte. |
| 404 | Territoire demandé inexistant. |
| 422 | Format ou valeur d'un paramètre invalide. |
| 503 | Cache indisponible lors du contrôle de disponibilité. |

Une consultation filtrée ne retournant aucun résultat renvoie une liste vide avec un statut HTTP 200.

## 7. Démarrage, arrêt et actualisation

### 7.1. Démarrage

Depuis le notebook [`api.ipynb`](../notebooks/api.ipynb), après exécution des cellules préalables, exécuter la cellule 1.5.1 :

```python
from serveur import demarrer, arreter

demarrer()
```

- Adresse de l'API : http://127.0.0.1:8000
- Documentation interactive Swagger : http://127.0.0.1:8000/docs
- Schéma OpenAPI : http://127.0.0.1:8000/openapi.json
- Délai maximal de démarrage : 240 secondes.
- Journalisation du serveur : `logs/api.log`.

La documentation Swagger permet de consulter les routes, leurs paramètres et de tester les requêtes après authentification via le bouton `Authorize`.

Ces adresses sont accessibles localement lorsque le serveur FastAPI est démarré.

### 7.2. Arrêt

Exécuter la cellule 1.6.5 du notebook :

```python
arreter()
```

Cette fonction arrête le serveur et vérifie la libération du port 8000.

### 7.3. Actualisation des données

![Processus d'actualisation des données](../docs/images/actualisation_donnees_api.png)

*Figure 3 — Processus d'actualisation des données depuis le pipeline ETL jusqu'au tableau de bord Power BI.*

Après une mise à jour réussie des données MySQL par le pipeline ETL :

1. Réexécuter la cellule 1.5.1 (`demarrer()`) du notebook `api.ipynb` pour redémarrer l'API et recharger les trois vues SQL en mémoire.
2. Actualiser les données importées dans Power BI.

Ces deux opérations sont déclenchées manuellement.

## 8. Validation et performances

### 8.1. Résultats des tests

Les tests techniques et fonctionnels sont réalisés dans le notebook `notebooks/api.ipynb`.

| Contrôle | Résultat |
| --- | --- |
| Connexion MySQL avec le compte en lecture seule | Validée |
| Rétrocompatibilité de la connexion ETL | Validée |
| Chargement des trois vues SQL | Validé |
| Tests fonctionnels HTTP | 8/8 |
| Tests d'authentification et de gestion des erreurs HTTP | 6/6 |
| Tests de performances et de compression GZip | 3/3 |
| **Total des tests HTTP** | **17/17** |

Aucune erreur HTTP 500 n'a été rencontrée lors des tests réalisés.

### 8.2. Performances observées

Tests réalisés le 14/12/2026 en environnement local.

- Temps de chargement initial du cache dans le notebook : 156,40 secondes.
- Temps de démarrage de l'API : 165,30 secondes.
- Nombre total de lignes mises en cache : 100 596.
- Timeout des requêtes HTTP dans le notebook : 120 secondes.

| Route | Dimensions | Temps HTTP (s) | Conversion JSON (s) | Temps total (s) |
| --- | ---: | ---: | ---: | ---: |
| `/departements` | (96, 33) | 0,18 | 0,21 | 0,39 |
| `/communes` | (34 746, 35) | 14,67 | 1,52 | 16,19 |
| `/sites` | (65 754, 5) | 4,30 | 0,52 | 4,82 |
| **Total cumulé** | | **19,15** | **2,25** | **21,40** |

*Temps total mesuré côté client, conversion JSON comprise.*

Le temps HTTP comprend notamment la sérialisation des données côté serveur, leur transfert et leur décompression côté client.

La route `/communes` présente le temps de réponse le plus élevé en raison du volume de données retourné. Les temps mesurés restent compatibles avec l'utilisation envisagée de Power BI en mode Import.

### 8.3. Efficacité de la compression GZip

| Route | Volume JSON (Mo) | Volume compressé (Mo) | Réduction |
| --- | ---: | ---: | ---: |
| `/departements` | 0,09 | 0,01 | 87,82 % |
| `/communes` | 35,17 | 1,58 | 95,50 % |
| `/sites` | 8,23 | 0,98 | 88,09 % |
| **Total cumulé** | **43,49** | **2,57** | **≈ 94,09 %** |

*Volumes cumulés des trois routes de consultation.*

Les volumes sont exprimés en mégaoctets (1 Mo = 1 000 000 octets).

Les taux de réduction individuels sont calculés à partir des volumes en octets, avant arrondi. Le taux de réduction global est estimé à partir des volumes cumulés affichés.

La compression GZip réduit significativement le volume des données transférées, notamment pour la route `/communes`, dont le volume est réduit de 95,50 %.

### 8.4. Bilan des performances

Les performances observées confirment la pertinence des choix techniques retenus :

- Chargement initial des trois vues SQL en mémoire.
- Consultation sans recalcul des KPI ni interrogation supplémentaire de MySQL.
- Filtrage des données côté API.
- Compression GZip des réponses volumineuses.

À ce stade, les résultats obtenus ne justifient pas l'ajout d'une dépendance supplémentaire telle qu'ORJSON.

## 9. Limites

- API exécutée localement, adaptée à la démonstration et reproductible sur un autre environnement après installation et configuration des prérequis. Aucun déploiement sur un serveur distant n'est prévu dans le périmètre du projet.
- Authentification par clé API sans HTTPS dans l'environnement local.
- Consommation de mémoire liée au chargement intégral des vues SQL.
- Actualisation du cache nécessitant un redémarrage du serveur.
- Mesures de performances ponctuelles réalisées en environnement local.
- Absence de tests de charge simultanée.
- Absence de simulation d'indisponibilité du cache (HTTP 503).
- Performances d'importation dans Power BI restant à valider.
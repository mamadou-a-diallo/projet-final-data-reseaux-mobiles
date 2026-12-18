
# Projet Final : Anticiper la montée en charge des réseaux mobiles. 

Identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles en France métropolitaine pour orienter la planification du déploiement des antennes.

## 1.  **Contexte** :

L’augmentation de la consommation des données mobiles et le développement des réseaux mobiles 4G et 5G posent de nouveaux enjeux aux opérateurs télécoms en matière de dimensionnement et de planification de déploiement des antennes. Les disparités territoriales en termes de densité de population, de répartition des sites radiomobiles et de qualité de service nécessitent d’identifier les zones susceptibles de présenter une pression sur les infrastructures existantes.

 ## 2. Problématique
- **Question centrale** : Comment identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles en France métropolitaine pour orienter la planification du déploiement des antennes ?
- **Utilisateur** : Opérateurs Télécoms
- **Questions d'analyse :**

1. Quels territoires présentent une pression démographique potentielle sur les infrastructures radiomobiles ?
2. Quels territoires présentent des performances de débit DL et UL relativement faibles ?
3. Comment le croisement des indicateurs démographiques, infrastructurels et radio permet-il d'orienter la priorisation des investigations et du déploiement des antennes ?

## 3. Indicateurs clés (KPI)

| KPI | Calcul | Statut | Décision éclairée |
| --- | --- | --- | --- |
| Densité de population (hab/km²) | Population / superficie en km² | Principal | Identifier les besoins capacitaires potentiels. |
| Habitants par site mobile (hab/site) | Population / nombre de supports physiques opérationnels distincts | Principal | Identifier les besoins potentiels de renforcement des infrastructures. |
| Débit DL médian (Mbps) | Médiane des débits valides DOWNLOAD | Principal | Identifier les territoires présentant de faibles performances de téléchargement afin de prioriser les investigations. |
| Débit UL médian (Mbps) | Médiane des débits valides UPLOAD | Principal | Identifier les territoires présentant de faibles performances d'émission afin de prioriser les investigations. |
| RSRP médian global (dBm) | Médiane des RSRP valides, tous protocoles confondus | Complémentaire | Orienter les investigations sur la couverture radio. |
| RSRQ médian global (dB) | Médiane des RSRQ valides, tous protocoles confondus | Complémentaire | Orienter les investigations sur la qualité radio. |

Les KPI sont calculés aux niveaux communal et départemental, tous opérateurs confondus.

**Contextualisation radio :** les médianes RSRP_DL, RSRQ_DL, RSRP_UL et RSRQ_UL, accompagnées de leurs effectifs et de leurs statuts, permettent d'approfondir l'interprétation des débits correspondants.

### 3.1. Analyse exploratoire et catégorisation

L'EDA porte sur 34 746 communes et 96 départements de France métropolitaine.

- Analyse des effectifs, distributions, valeurs atypiques et corrélations de Spearman.
- Définition et validation des catégories et des seuils minimaux d'effectif.
- Contextualisation radio des débits DL et UL.
- Enrichissement et validation des vues SQL territoriales.

Les mesures QoS concernent 4,74 % des communes et 100 % des départements, justifiant une analyse principalement départementale, complétée par une exploration communale.

La catégorisation permet d'identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles, sans démontrer leur saturation effective. Les territoires disposant d'un nombre insuffisant de mesures QoS ne sont pas catégorisés pour les KPI concernés.

**Documentation :**

- [Notebook d'analyse exploratoire](notebooks/eda_kpi.ipynb)
- [Exploitation SQL et règles de catégorisation](sql/exploitation_sql.md)
- [Figures de l'analyse exploratoire et images illustratives du projet](docs/images/)


## 4. Sources de données

| Source | Type | Contenu | Collecte | Fréquence d'actualisation recommandée |
| --- | --- | --- | --- | --- |
| ANFR – Données sur les réseaux mobiles | ZIP (CSV) | Supports physiques, stations mobiles, opérateurs, technologies déployées, coordonnées géographiques, dates de mise en service et statuts opérationnels. | Script Python | hebdomadaire |
| ARCEP – Qualité de service mobile | CSV | Mesures de débits descendants et montants, indicateurs radio (RSRP, RSRQ), opérateurs et localisation géographique. | Script Python | annuelle |
| API Géo (geo.api.gouv.fr) | API (GeoJSON et JSON) | Contours géographiques, population, superficie des communes, rattachements départementaux et régionaux, correspondances entre anciens et actuels codes INSEE. | Script Python | annuelle |

## 5. Architecture du pipeline

![Architecture du pipeline de données radiomobiles](docs/images/architecture_pipeline.png)

*Architecture du pipeline, depuis la collecte des données Open Data jusqu'à leur exploitation dans Power BI via MySQL et FastAPI.*

| Étape | Rôle dans ce projet | Où dans le dépôt | Statut |
|---|---|---|---|
| 1. Sources | Données ANFR sur les sites radiomobiles, mesures de qualité de service ARCEP et données géographiques et démographiques API Géo. | `data/raw/`, `data/reference/` | Validé |
| 2. Collecte | Télécharger les données sources ou réutiliser les fichiers locaux et conserver une copie brute. | `scripts/collecte.py`, `scripts/pipeline.py` | Validé |
| 3. Nettoyage et transformation | Nettoyer, typer, harmoniser les données, contrôler leur qualité et assurer leur cohérence intersources. | `scripts/`, `notebooks/`, `data/interim/`, `data/processed/` | Validé |
| 4. Stockage | Intégrer les données préparées dans la base MySQL `reseaux_mobiles_db` et garantir leur intégrité. | `scripts/`, `sql/` | Validé |
| 5. Agrégation et calcul des KPI | Calculer les six KPI aux niveaux communal et départemental, réaliser l'analyse exploratoire, définir les catégories et produire les vues SQL d'exploitation. | `sql/calcul_kpi.sql`, `notebooks/eda_kpi.ipynb` | Validé |
| 6. API REST | Mettre à disposition les KPI territoriaux, la localisation des supports radiomobiles et les contours communaux colorés via une API REST avec deux caches en mémoire, authentification des routes métier et compression GZip. | `api/`, `notebooks/api.ipynb` | Validé |
| 7. Exploitation | Visualiser les six KPI dans Power BI, explorer les territoires aux niveaux départemental et communal par Drillthrough, analyser les disparités territoriales et formuler des recommandations métier. | `dashboard/`, `sql/analyse_metier.sql`, `dashboard/analyse_metier.md` | Validé |

![Architecture générale simplifiée de l'API REST](docs/images/architecture_api_simplifiee.png)

*Architecture simplifiée de la mise à disposition des données MySQL via FastAPI pour leur exploitation dans Power BI.*

Pour plus de détails sur les choix techniques, l'architecture, la sécurité, les routes REST et les résultats des tests, consulter la [documentation technique de l'API REST](api/README_api.md).

## 6. Organisation du dépôt

- `data/raw/` : les données sources collectées, avant préparation.
- `data/interim/` : les données intermédiaires au format Parquet, utilisées lors du développement et des tests de validation.
- `data/processed/` : les données nettoyées, harmonisées et validées, prêtes pour l'injection MySQL et l'exploitation géographique.
- `data/reference/` : le référentiel auxiliaire des correspondances entre anciens et actuels codes INSEE.
- `notebooks/` : les notebooks Jupyter de collecte, de préparation, d'exploration et d'analyse des données.
- `scripts/` : les scripts Python de collecte, de préparation, d'harmonisation, d'injection MySQL et d'orchestration du pipeline ETL.
- `sql/` : les scripts SQL de création, d'administration et d'analyse de la base MySQL, le modèle MySQL Workbench et la documentation associée.
- `api/` : les modules de l'API REST FastAPI et sa documentation technique.
- `dashboard/` : le rapport Power BI destiné au dépôt, les fichiers cartographiques et la documentation relative à Power BI et à l'analyse métier.
- `docs/` : la fiche projet, la fiche RGPD, le glossaire, le journal d'utilisation de l'IA, les illustrations et les résultats des tests de validation.
- `logs/` : les journaux d'exécution du pipeline ETL et API générés automatiquement.

**Note :** les fichiers de données des dossiers `data/raw/`, `data/interim/`, `data/processed/` ainsi que les journaux d'exécution ne sont pas versionnés sur GitHub.

## 7. Technologies

Python (pandas, NumPy, GeoPandas, Shapely, requests, PyArrow, Matplotlib, Seaborn) · Jupyter Notebook · MySQL / SQLAlchemy / PyMySQL · FastAPI / Uvicorn · Power BI (Power Query, DAX, Azure Maps) · Git / GitHub · IA générative (ChatGPT) utilisée comme copilote.


## 8. Procédure de lancement du projet (ETL → MySQL → FastAPI → Power BI)

### 8.1. Configuration initiale

Prérequis : 

- Python 3.14.6 (environnement de validation : Anaconda, Windows 64 bits).
- Jupyter Notebook pour l'exécution des notebooks.
- MySQL Server, MySQL Workbench, Power BI Desktop.

Depuis la racine du projet, installer les dépendances :

```bash
python -m pip install -r requirements.txt
```

- Créer le fichier `.env` à partir de `.env.example` et renseigner les identifiants MySQL et la clé API.
- Configurer la base et les comptes MySQL en suivant la [documentation de modélisation MySQL](sql/modelisation_mysql.md), notamment le script `sql/administration_mysql.sql`.

### 8.2. Exécution du pipeline ETL

Si les données sources sont déjà disponibles localement :

```bash
python scripts/pipeline.py --local
```
sinon : 

```bash
python scripts/pipeline.py
```
Dans les deux modes d'exécution, le pipeline orchestre la collecte, la préparation, l'harmonisation, les contrôles qualité et l'injection dans MySQL.

### 8.3. Calcul des KPI

Exécuter `sql/calcul_kpi.sql` dans MySQL Workbench afin de créer les vues SQL d'exploitation.


### 8.4. Démarrage de FastAPI

Ouvrir `notebooks/api.ipynb`, exécuter les cellules de configuration des chemins et de la clé API de la section 1, puis la cellule de démarrage du serveur de la section 5 (`demarrer()`).

- API locale : http://127.0.0.1:8000
- Documentation Swagger : http://127.0.0.1:8000/docs

Consulter la [documentation technique de l'API](api/README_api.md).


### 8.5. Exploitation dans Power BI

- Ouvrir le fichier `dashboard/data_reseaux_mobiles_depot.pbix`.
- Les données tabulaires déjà importées sont consultables sans actualisation.
- Pour actualiser les données, renseigner une clé API valide dans les trois requêtes Power Query : `departements`, `communes` et `sites`.
- Maintenir FastAPI actif pour permettre le chargement dynamique des contours communaux dans Azure Maps.

Le rapport est destiné à une utilisation locale dans Power BI Desktop.

Consulter la [documentation du tableau de bord Power BI](dashboard/README_powerbi.md).


### 8.6. Documentation complémentaire

- [Modélisation et configuration MySQL](sql/modelisation_mysql.md)
- [Exploitation SQL et catégorisation des KPI](sql/exploitation_sql.md)
- [Documentation technique de l'API REST](api/README_api.md)
- [Documentation Power BI](dashboard/README_powerbi.md)
- [Analyse métier, conclusions et recommandations](dashboard/analyse_metier.md)
- [RGPD et protection des données](docs/fiche_rgpd.md)
- [Glossaire technique](docs/glossaire.md)


## 9. Avancement

- [x] Définition du sujet, des KPI et création du dépôt GitHub
- [x] Collecte des données
- [x] Préparation individuelle des données (nettoyage et homogénéisation)
- [x] Harmonisation intersources et validation des datasets finaux
- [x] Automatisation et validation du pipeline de préparation
- [x] Modélisation et création de la base MySQL
- [x] Injection automatisée des données et validation du pipeline ETL complet
- [x] Analyse exploratoire des données (EDA), requêtes SQL et calcul des KPI
- [x] Développement de l'API REST avec FastAPI
- [x] Création du tableau de bord Power BI
- [x] Tests finaux et documentation du projet
- [ ] Préparation de la soutenance

La recette finale du 18/12/2026 valide l'exploitation MySQL, FastAPI et Power BI. La validation antérieure du pipeline ETL est conservée, sans nouvelle injection MySQL.

## 10. Limites et perspectives d'amélioration

### 10.1. Limites et points de vigilance

- Les KPI caractérisent une pression potentielle sur les infrastructures radiomobiles et non une saturation effective du réseau.
- Les données publiques exploitées ne renseignent pas directement le trafic mobile local, la charge des cellules ni leur capacité réelle.
- L'échantillonnage QoS présente une couverture communale limitée et des effectifs variables selon les territoires.
- Les mesures QoS exploitées ne permettent pas de distinguer de manière fiable les technologies 4G et 5G.
- Les KPI sont calculés tous opérateurs confondus.
- Les sources présentent des temporalités différentes.
- Les corrélations observées ne démontrent pas de relations causales.
- Les catégories et les seuils minimaux d'effectif constituent des règles d'analyse propres au projet.
- L'API est exécutée localement et le rapport Power BI n'est pas publié en ligne.

### 10.2. Perspectives d'amélioration

- Automatiser la récupération de la dernière archive hebdomadaire ANFR via l'API data.gouv.fr, tout en conservant la possibilité d'exploiter une version figée pour garantir la reproductibilité.
- Automatiser l'actualisation des données, du pipeline ETL jusqu'au tableau de bord Power BI.
- Enrichir l'analyse avec des données de trafic, de capacité et de charge des cellules, sous réserve de leur disponibilité.
- Approfondir l'analyse par opérateur et par technologie lorsque les données le permettent.
- Introduire une dimension temporelle pour suivre l'évolution des KPI territoriaux.
- Optimiser les performances cartographiques et approfondir les tests de charge de l'API.
- Envisager un déploiement distant sécurisé de l'API et du tableau de bord.


## 11. Utilisation de l'IA

L'IA générative ChatGPT a été utilisée comme copilote pour accompagner la réflexion méthodologique, le développement, les tests et la documentation du projet.

L'utilisation de l'IA générative, les propositions retenues et les arbitrages effectués sont documentés dans le [journal d'utilisation de l'IA](docs/journal_ia.md).

---
## Mamadou Diallo · Formation Data Analyst & IA · DataSuits

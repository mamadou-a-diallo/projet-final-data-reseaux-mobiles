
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
| Débit DL médian (Mbps) | Médiane des débits valides DOWNLOAD | Principal | Prioriser les investigations sur les faibles débits DL. |
| Débit UL médian (Mbps) | Médiane des débits valides UPLOAD | Principal | Prioriser les investigations sur les faibles débits UL. |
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

La catégorisation permet d'identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles, sans démontrer leur saturation effective.

![Synthèse de la catégorisation des KPI](docs/images/eda_synthese_categories.png)

**Documentation :**

- [Notebook d'analyse exploratoire](notebooks/eda_kpi.ipynb)
- [Exploitation SQL et règles de catégorisation](docs/exploitation_sql.md)
- [Figures de l'analyse exploratoire](docs/images/)


## 4. Sources de données

| Source | Type | Contenu | Collecte | Fréquence d'actualisation recommandée |
| --- | --- | --- | --- | --- |
| ANFR – Données sur les réseaux mobiles | ZIP (CSV) | Supports physiques, stations mobiles, opérateurs, technologies déployées, coordonnées géographiques, dates de mise en service et statuts opérationnels. | Script Python | hebdomadaire |
| ARCEP – Qualité de service mobile | CSV | Mesures de débits descendants et montants, indicateurs radio (RSRP, RSRQ), opérateurs et localisation géographique. | Script Python | annuelle |
| API Géo (geo.api.gouv.fr) | API (GeoJSON et JSON) | Contours géographiques, population, superficie des communes, rattachements départementaux et régionaux, correspondances entre anciens et actuels codes INSEE. | Script Python | annuelle |

## 5. Architecture du pipeline

## 6. Organisation du dépôt

- `data/raw/` : les données sources collectées, avant préparation.
- `data/interim/` : les données intermédiaires au format Parquet, utilisées lors du développement et des tests de validation.
- `data/processed/` : les données nettoyées, harmonisées et validées, prêtes pour l'injection MySQL et l'exploitation géographique.
- `data/reference/` : le référentiel auxiliaire des correspondances entre anciens et actuels codes INSEE.
- `notebooks/` : les notebooks Jupyter de collecte, de préparation, d'exploration et d'analyse des données.
- `scripts/` : les scripts Python de collecte, de préparation, d'harmonisation, d'injection MySQL et d'orchestration du pipeline ETL.
- `sql/` : les scripts SQL de création de la base MySQL, des tables et les requêtes d'analyse.
- `api/` : l'API REST développée avec FastAPI pour exposer les données et les indicateurs.
- `dashboard/` : le rapport Power BI et ses captures d'écran.
- `docs/` : la fiche projet, la documentation technique et les résultats des tests de validation.
- `logs/` : les journaux d'exécution du pipeline ETL, générés automatiquement.

**Note :** les fichiers de données des dossiers `data/raw/`, `data/interim/`, `data/processed/` ainsi que les journaux d'exécution ne sont pas versionnés sur GitHub.

## 7. Technologies

## 8. Lancer le projet

## 9. Avancement

- [x] Définition du sujet, des KPI et création du dépôt GitHub
- [x] Collecte des données
- [x] Préparation individuelle des données (nettoyage et homogénéisation)
- [x] Harmonisation intersources et validation des datasets finaux
- [x] Automatisation et validation du pipeline de préparation
- [x] Modélisation et création de la base MySQL
- [x] Injection automatisée des données et validation du pipeline ETL complet
- [x] Analyse exploratoire des données (EDA), requêtes SQL et calcul des KPI
- [ ] Développement de l'API REST avec FastAPI
- [ ] Création du tableau de bord Power BI
- [ ] Tests finaux et documentation du projet
- [ ] Préparation de la soutenance

## 10. Limites et points de vigilance

- Les KPI caractérisent une pression potentielle sur les infrastructures radiomobiles et non une saturation effective du réseau.
- Les données publiques ne renseignent pas directement le trafic mobile local, la charge des cellules ni leur capacité réelle.
- L'échantillonnage QoS présente une couverture communale limitée et des effectifs variables selon les territoires.
- Les mesures QoS ne permettent pas de distinguer de manière fiable les technologies 4G et 5G.
- Les sources présentent des temporalités différentes.
- Les corrélations observées ne démontrent pas de relations causales.
- Les catégories et les seuils minimaux d'effectif constituent des règles d'analyse propres au projet.


## 11. Utilisation de l'IA

---
Mamadou Diallo· Formation Data Analyst & IA · DataSuits

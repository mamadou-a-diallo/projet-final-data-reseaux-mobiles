
# Projet Final : Anticiper la montée en charge des réseaux mobiles. 

Identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles en France métropolitaine pour orienter la planification du déploiement des antennes.

## 1.  **Contexte** :

L’augmentation de la consommation des données mobiles et le développement des réseaux mobiles 4G et 5G posent de nouveaux enjeux aux opérateurs télécoms en matière de dimensionnement et de planification de déploiement des antennes. Les disparités territoriales en termes de densité de population, de répartition des sites radiomobiles et de qualité de service nécessitent d’identifier les zones susceptibles de présenter une pression sur les infrastructures existantes.


 ## 2. Problématique
- **Question centrale** : Comment identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles en France métropolitaine pour orienter la planification du déploiement des antennes ?
- **Utilisateur** : Opérateurs Télécoms
- **Questions d'analyse :** :
  1-
  2-
  3-

## 3. Indicateurs clés (KPI):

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
- [ ] Modélisation et création de la base MySQL
- [ ] Injection automatisée des données et validation du pipeline ETL complet
- [ ] Analyse exploratoire des données (EDA), requêtes SQL et calcul des KPI
- [ ] Développement de l'API REST avec FastAPI
- [ ] Création du tableau de bord Power BI
- [ ] Tests finaux et documentation du projet
- [ ] Préparation de la soutenance

## 10. Limites et points de vigilance

## 11. Utilisation de l'IA

---
Mamadou Diallo· Formation Data Analyst & IA · DataSuits

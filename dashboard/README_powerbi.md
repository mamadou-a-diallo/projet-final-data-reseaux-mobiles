# Tableau de bord Power BI — Réseaux mobiles en France métropolitaine

## 1. Objectif

Le tableau de bord permet d'explorer les disparités territoriales en matière d'infrastructures radiomobiles, de pression démographique potentielle et de qualité de service, aux échelles départementale et communale.

## 2. Sources de données

### 2.1. Données tabulaires

| Table Power BI | Route REST | Nombre de lignes |
| --- | --- | ---: |
| `departements` | `/departements` | 96 |
| `communes` | `/communes` | 34 746 |
| `sites` | `/sites` | 65 754 |

Les trois requêtes sont importées via Power Query et utilisent l'en-tête HTTP `X-API-Key`.

### 2.2. Données géographiques

| Données | Source | Mode de chargement |
| --- | --- | --- |
| Contours départementaux | `dashboard/cartographie/contours_departements.geojson` | Fichier statique |
| Contours communaux | `/cartographie/communes/{code_departement}/{kpi}.geojson` | URL dynamique FastAPI |
| Localisation des supports radiomobiles | Coordonnées géographiques de la table `sites` | Données tabulaires importées |

Les contours départementaux et communaux sont issus du référentiel géographique préparé par le pipeline ETL.

## 3. Modélisation des données

| Table parent | Clé de relation | Table enfant | Cardinalité |
| --- | --- | --- | --- |
| `departements` | `code_departement` | `communes` | 1:N |
| `communes` | `code_insee` | `sites` | 1:N |

Les relations sont actives et le filtrage est unidirectionnel, du département vers les communes, puis vers les supports radiomobiles.

Deux tables déconnectées complètent le modèle :

- `Selection_KPI` : sélection du KPI cartographique.
- `Profil_KPI` : affichage simultané des six KPI dans le panneau de diagnostic territorial.

Les médianes et les ratios calculés dans MySQL ne font pas l'objet d'une somme dans Power BI.

![Modèle de données Power BI](../docs/images/modele_powerbi.png)

*Figure 1 — Modèle de données Power BI, relations territoriales et tables déconnectées de sélection et de présentation des KPI.*

## 4. Cartographie Azure Maps

### 4.1. Cartographie départementale

Les contours départementaux sont chargés dans une couche de référence statique. Leur coloration est définie par mise en forme conditionnelle à partir des catégories du KPI sélectionné.

![Analyse départementale — Bouches-du-Rhône](../docs/images/Analyse_dept_Bouches-du-Rhone-13.png)

### 4.2. Cartographie communale

La cartographie communale repose sur la superposition de deux couches dans un même visuel Azure Maps :

- Une couche de référence GeoJSON générée dynamiquement par FastAPI selon le département et le KPI sélectionnés.
- Une couche de points représentant les supports physiques radiomobiles.

Cette approche permet de contourner la difficulté de superposition et de coloration dynamique de deux jeux de données indépendants dans un même visuel.

L'URL du GeoJSON communal est construite par la mesure DAX `URL_GeoJSON_Communes`. Son chargement nécessite un serveur FastAPI actif.

![Analyse communale — Marseille](../docs/images/Analyse_Marseille-13055.png)

### 4.3. Cohérence cartographique

Les palettes de couleurs sont harmonisées entre les deux niveaux territoriaux, conformément aux catégories validées lors de l'analyse exploratoire.

## 5. Calculs DAX

### 5.1. Colonne calculée

| Table | Colonne | Rôle |
| --- | --- | --- |
| `departements` | `Libelle_Departement` | Libellé d'affichage du département. |

### 5.2. Mesures DAX

| Table | Mesures | Rôle |
| --- | --- | --- |
| `departements` | `Titre_Page_Departements` | Titre dynamique de la page départementale. |
| `Selection_KPI` | `KPI_Selectionne`, `Info_KPI` | Sélection et contextualisation du KPI. |
| `Selection_KPI` | `Categorie_KPI_Departement`, `Categorie_KPI_Selectionne`, `Couleur_KPI_Departement` | Identification des catégories et coloration cartographique. |
| `Selection_KPI` | `URL_GeoJSON_Communes` | Construction de l'URL cartographique dynamique. |
| `Selection_KPI` | `Legende_Cartographique` | Légende dynamique des couleurs. |
| `Selection_KPI` | `Titre_Carte_Communes`, `Titre_Carte_Departements`, `Titre_Page_Communes` | Titres dynamiques. |
| `sites` | `Nom_Commune`, `Supports_ANFR` | Identification communale et affichage des effectifs ANFR. |
| `Profil_KPI` | `Profil_Valeur`, `Profil_Valeur_Departement` | Affichage des valeurs des KPI. |
| `Profil_KPI` | `Profil_Categorie`, `Profil_Categorie_Departement` | Affichage des catégories des KPI. |
| `Profil_KPI` | `Profil_Couleur`, `Profil_Couleur_Departement` | Mise en forme conditionnelle du profil territorial. |
| `Profil_KPI` | `Effectifs_ARCEP` | Affichage des nombres de mesures QoS valides. |

Les mesures DAX exploitent les KPI et les catégories calculés dans MySQL, sans recalcul des médianes ni des seuils de catégorisation.

## 6. Organisation du rapport et analyse métier

### 6.1. Analyse départementale

- Cartographie des six KPI à l'échelle de la France métropolitaine.
- Sélection d'un département et consultation de son profil radio et démographique.
- Affichage des effectifs ARCEP et ANFR.
- Navigation vers l'analyse communale.

### 6.2. Analyse communale

- Navigation par exploration détaillée (Drillthrough) depuis un département.
- Superposition des contours communaux colorés et des supports radiomobiles.
- Sélection d'une commune et consultation de son profil territorial.
- Retour vers la page départementale.

### 6.3. Analyse métier

Le croisement des KPI permet d'identifier les territoires nécessitant des investigations complémentaires et d'orienter les recommandations de planification radiomobile.

Les études de cas, interprétations et recommandations sont présentées dans le document [Analyse métier](analyse_metier.md).

## 7. Actualisation et sécurité

Le rapport est destiné à une utilisation locale dans Power BI Desktop.

Pour actualiser les données tabulaires, le serveur FastAPI doit être actif et une clé API valide doit être renseignée dans les trois requêtes Power Query.

Le fichier PBIX destiné au dépôt ne contient pas la clé API réelle.

Pour plus de détails, consulter la [documentation FastAPI](../api/README_api.md).


## 8. Limites

- Dépendance à FastAPI pour le chargement dynamique des contours communaux.
- Absence d'informations-bulles natives sur les polygones de la couche de référence communale, compensée par le panneau de détail territorial.
- Couverture communale limitée des mesures QoS.
- Absence de publication dans Power BI Service.


## 9. Mode opératoire d'utilisation du rapport

1. Démarrer FastAPI depuis la section 5 du notebook `api.ipynb`.
2. Ouvrir le fichier `data_reseaux_mobiles_depot.pbix` dans Power BI Desktop.
3. Dans la page « Analyse départementale », sélectionner un KPI et un département.
4. Accéder à la page « Analyse communale » par l'exploration détaillée (Drillthrough).
5. Sélectionner une commune pour consulter son profil territorial, ses KPI et la localisation des supports radiomobiles.
6. Revenir à la page départementale pour poursuivre l'analyse.

Le rapport contient les données déjà importées. Aucune actualisation n'est nécessaire pour sa consultation. FastAPI doit toutefois être actif pour permettre le chargement dynamique des contours communaux.

Toute actualisation des données importées nécessite de renseigner une clé API valide dans les trois requêtes Power Query, conformément à la configuration de l'API.
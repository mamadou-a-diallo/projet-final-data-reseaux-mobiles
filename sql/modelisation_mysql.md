# Modélisation et intégration MySQL

## 1. Dictionnaire de données

Le dictionnaire de données s'appuie sur les trois fichiers CSV préparés et validés, présents dans `data/processed`.

Il décrit les attributs retenus, leurs types SQL, leurs règles d'intégrité, leurs significations, leurs sources et leurs rôles dans le modèle de données.

Les volumes indiqués correspondent aux données préparées et validées avant injection dans MySQL.

### 1.1. Référentiel des communes – geo_communes

- Source : `geo_communes_clean.csv`
- Granularité : une ligne par commune.
- Nombre de lignes : 34 746.
- Identifiant métier : `code_insee`.

| Attribut | Type SQL | Règles | Description | Source | Rôle |
|---|---|---|---|---|---|
| code_insee | CHAR(5) | PK, NOT NULL, format INSEE | Code INSEE de la commune | API Géo : code | Identifiant métier, jointure |
| nom_commune | VARCHAR(100) | NOT NULL | Nom de la commune | API Géo : nom | Descriptif |
| code_departement | CHAR(2) | NOT NULL, format départemental | Code du département | API Géo : departement.code | Regroupement territorial |
| nom_departement | VARCHAR(50) | NOT NULL | Nom du département | API Géo : departement.nom | Descriptif |
| code_region | CHAR(2) | NOT NULL, format régional | Code de la région | API Géo : region.code | Regroupement territorial |
| nom_region | VARCHAR(50) | NOT NULL | Nom de la région | API Géo : region.nom | Descriptif |
| population | INT UNSIGNED | NOT NULL, ≥ 0 | Nombre d'habitants | API Géo : population | KPI |
| surface_km2 | DECIMAL(10,4) | NOT NULL, > 0 | Superficie communale en km² | API Géo : surface, conversion en km² | KPI |

**Règles de la table :**

- Unicité et non-nullité du code INSEE.
- Cohérence des rattachements administratifs : commune, département et région.
- Périmètre limité à la France métropolitaine.
- Population positive ou nulle et superficie strictement positive.

### 1.2. Installations radio – anfr_site

- Source : `anfr_site_clean.csv`
- Granularité : une ligne par combinaison support physique, station ANFR et technologie/fréquence.
- Nombre de lignes : 719 392.
- Identifiant métier composite : `id_support`, `id_station_anfr`, `techno_frequence`.

| Attribut | Type SQL | Règles | Description | Source | Rôle |
|---|---|---|---|---|---|
| operateur | VARCHAR(32) | NOT NULL, opérateur valide | Opérateur mobile | ANFR : adm_lb_nom | Filtre |
| id_support | INT UNSIGNED | PK composite, NOT NULL | Identifiant du support physique | ANFR : sup_id | Identifiant composite, KPI |
| techno_frequence | VARCHAR(20) | PK composite, NOT NULL | Technologie radio et bande de fréquences | ANFR : emr_lb_systeme | Identifiant composite, filtre |
| date_mise_service | DATE | NOT NULL, date valide | Date de mise en service | ANFR : emr_dt | Descriptif |
| code_departement | CHAR(2) | NOT NULL, format départemental | Code du département | ANFR : sta_nm_dpt | Regroupement territorial, traçabilité |
| code_insee | CHAR(5) | FK, NOT NULL, format INSEE | Code INSEE de la commune | ANFR : code_insee, harmonisé | Jointure |
| generation | CHAR(2) | NOT NULL, 2G/3G/4G/5G | Génération mobile | ANFR : generation | Filtre |
| id_station_anfr | CHAR(10) | PK composite, NOT NULL | Identifiant de la station ANFR | ANFR : sta_nm_anfr | Identifiant composite |
| code_postal | CHAR(5) | NOT NULL, exactement cinq chiffres | Code postal normalisé | ANFR : adr_nm_cp | Descriptif |
| statut_operationnel | VARCHAR(40) | NOT NULL, statut opérationnel valide | Statut opérationnel de l'installation | ANFR : statut | Filtre |
| latitude | DOUBLE | NOT NULL, entre 41 et 52 | Latitude en degrés décimaux | ANFR : coordonnees | Localisation |
| longitude | DOUBLE | NOT NULL, entre -6 et 10 | Longitude en degrés décimaux | ANFR : coordonnees | Localisation |
| statut_coherence_spatiale | VARCHAR(40) | NOT NULL, statut spatial valide | Résultat du contrôle spatial | Harmonisation intersources : attribut dérivé | Contrôle qualité |

**Règles de la table :**

- Unicité et non-nullité de la clé métier composite.
- Intégrité référentielle du code INSEE avec geo_communes.
- Cohérence entre la technologie radio et la génération mobile.
- Conservation des installations dont le statut est En service ou Techniquement opérationnel.
- Cohérence entre le code département et le code INSEE.
- Respect du format des codes postaux sur cinq chiffres.
- Respect des bornes géographiques métropolitaines.

### 1.3. Mesures de qualité de service – arcep_qos

- Source : `arcep_qos_clean.csv`
- Granularité : une ligne par mesure de qualité de service mobile.
- Nombre de lignes : 338 823.
- Identifiant métier composite : `operateur`, `protocole`, `date_mesure`, `heure_mesure`, `latitude`, `longitude`.

| Attribut | Type SQL | Règles | Description | Source | Rôle |
|---|---|---|---|---|---|
| debit_dl | DECIMAL(13,9) | NULL autorisé, ≥ 0 | Débit descendant en Mbps | ARCEP : bitrate_dl | KPI |
| debit_ul | DECIMAL(13,9) | NULL autorisé, ≥ 0 | Débit montant en Mbps | ARCEP : bitrate_ul | KPI |
| date_mesure | DATE | PK composite, NOT NULL | Date de la mesure | ARCEP : date_start | Identifiant composite |
| heure_mesure | TIME | PK composite, NOT NULL, heure valide | Heure de la mesure | ARCEP : hour_start | Identifiant composite |
| code_insee | CHAR(5) | FK, NOT NULL, format INSEE | Code INSEE de la commune | ARCEP : insee_com, harmonisé | Jointure |
| code_departement | CHAR(2) | NOT NULL, format départemental | Code du département | ARCEP : insee_dep | Regroupement territorial, traçabilité |
| latitude | DECIMAL(8,6) | PK composite, NOT NULL, entre 41 et 52 | Latitude en degrés décimaux | ARCEP : latitude_start | Identifiant composite, localisation |
| longitude | DECIMAL(9,6) | PK composite, NOT NULL, entre -6 et 10 | Longitude en degrés décimaux | ARCEP : longitude_start | Identifiant composite, localisation |
| mcc | CHAR(3) | NULL autorisé | Code pays du réseau mobile | ARCEP : mcc_start | Descriptif |
| mnc | CHAR(2) | NULL autorisé | Code du réseau mobile | ARCEP : mnc_start | Descriptif |
| operateur | VARCHAR(32) | PK composite, NOT NULL, opérateur valide | Opérateur mobile | ARCEP : operator | Identifiant composite, filtre |
| protocole | VARCHAR(16) | PK composite, NOT NULL, protocole valide | Type de test (DOWNLOAD, UPLOAD, WEB, STREAM, LATENCY) | ARCEP : protocole | Identifiant composite, filtre |
| rsrp | DECIMAL(5,2) | NULL autorisé, domaine radio valide | Puissance du signal de référence en dBm | ARCEP : rsrp | KPI complémentaire |
| rsrq | DECIMAL(5,2) | NULL autorisé, domaine radio valide | Qualité du signal de référence en dB | ARCEP : rsrq | KPI complémentaire |
| situation | VARCHAR(16) | NOT NULL, situation valide | Conditions de mesure | ARCEP : situation | Filtre |
| zone | VARCHAR(20) | NOT NULL, zone valide | Catégorie territoriale (dense, intermédiaire, rurale, etc.) | ARCEP : zone | Filtre |
| statut_coherence_spatiale | VARCHAR(40) | NOT NULL, statut spatial valide | Résultat du contrôle spatial | Harmonisation intersources : attribut dérivé | Contrôle qualité |

**Règles de la table :**

- Unicité et non-nullité de la clé métier composite.
- Intégrité référentielle du code INSEE avec geo_communes.
- Cohérence entre le code département et le code INSEE.
- Validité des opérateurs, protocoles, situations et zones.
- Respect des bornes géographiques métropolitaines.
- Conservation des débits égaux à zéro.
- Respect des domaines de validité des mesures QoS et radio.
- Conservation des valeurs manquantes autorisées.

### 1.4. Conventions de modélisation

- PK : clé primaire garantissant l'unicité et la non-nullité de l'identifiant.
- PK composite : combinaison de plusieurs attributs constituant une seule clé primaire.
- FK : clé étrangère référençant la clé primaire de la table geo_communes.
- Les codes et identifiants comportant des zéros initiaux sont conservés sous forme textuelle.
- Les valeurs manquantes représentées par `\N` dans les CSV seront importées comme `NULL` dans MySQL.
- L'attribut dérivé `statut_coherence_spatiale` est conservé pour assurer la traçabilité du contrôle spatial.
- Les contours géographiques sont conservés séparément au format GeoParquet.
- Les codes département redondants sont conservés dans les tables ANFR et ARCEP pour assurer la traçabilité des données sources.
- Les six KPI seront calculés à partir des données stockées.
- Les règles métiers sont contrôlées dans le pipeline de préparation et les contraintes SQL essentielles seront implémentées dans MySQL.

### 1.5. Justification des décisions prises

#### Pourquoi trois tables et non une seule ?

Les trois sources de données présentent des granularités différentes : une commune, une installation radio et une mesure de qualité de service. Leur séparation permet de préserver les granularités et les identifiants métiers, de limiter la redondance des données et de garantir l'intégrité référentielle.

La table geo_communes constitue le référentiel commun aux tables anfr_site et arcep_qos. Pour le calcul des KPI, les données ANFR et ARCEP seront agrégées séparément avant leur rapprochement avec le référentiel communal, afin d'éviter la multiplication des lignes.

#### Quelles colonnes ne sont pas stockées et pourquoi ?

| Source | Attributs exclus (exemples) | Justification |
|---|---|---|
| ANFR | id | Identifiant technique source non nécessaire, remplacé par l'identifiant métier composite |
| ANFR | date_maj | Valeur constante dans le fichier collecté |
| ANFR | nat_id, sup_nm_haut, tpo_id, list_azimut | Attributs non nécessaires aux KPI et à la finalité du projet |
| ANFR | adr_lb_lieu, adr_lb_add1, adr_lb_add2, adr_lb_add3 | Informations d'adresse détaillées non nécessaires aux analyses territoriales |
| ANFR | com_cd_insee | Redondance avec code_insee |
| ANFR | coord, coordonnees | Redondance après extraction et validation des colonnes latitude et longitude |
| ARCEP | Colonnes entièrement vides | Absence d'information exploitable |
| ARCEP | zone_name | Information redondante avec zone |
| ARCEP | operating_system, operating_system_version, terminal, url | Attributs non nécessaires à la finalité du projet |
| ARCEP | latency_result, rscp, quality_correct, quality_perfect | Indicateurs non retenus parmi les KPI du projet |
| API Géo | codeEpci | Niveau territorial non retenu dans le périmètre d'analyse |
| API Géo | Attributs administratifs redondants | Conservation d'une seule représentation des codes administratifs |
| API Géo | geometry | Stockage séparé au format GeoParquet pour les besoins géographiques et cartographiques |

La liste exhaustive des colonnes supprimées et les justifications associées sont documentées dans les notebooks de préparation des données.

#### Pourquoi ces clés primaires ?

| Table | Clé primaire | Justification |
|---|---|---|
| geo_communes | code_insee | Identifiant officiel et unique de chaque commune du référentiel |
| anfr_site | id_support, id_station_anfr, techno_frequence | Identification unique d'une occurrence ANFR selon la granularité retenue |
| arcep_qos | operateur, protocole, date_mesure, heure_mesure, latitude, longitude | Identification unique d'une mesure QoS dans le périmètre des données préparées |

Les identifiants métiers retenus ont été contrôlés lors de la préparation des données. Leur conservation comme clés primaires évite l'introduction d'identifiants artificiels supplémentaires.

L'unicité et la non-nullité des clés seront vérifiées avant chaque injection dans MySQL.

#### Données personnelles : oui ou non ?

Aucune donnée personnelle directe n'a été identifiée dans les attributs retenus. Les données exploitées concernent principalement les infrastructures radiomobiles, les campagnes techniques de mesure de qualité de service et les caractéristiques territoriales.

Le faible risque potentiel d'identification indirecte lié aux coordonnées et horodatages des mesures ARCEP, ainsi que les mesures de protection retenues, sont documentés dans la [fiche RGPD](../docs/fiche_rgpd.md).


## 2. Modélisation des données

### 2.1. Règles de gestion

| Référence | Règle de gestion |
|---|---|
| RG01 | Une commune est identifiée de manière unique par son code INSEE. |
| RG02 | Une commune peut comporter zéro, une ou plusieurs occurrences ANFR (0,n). |
| RG03 | Chaque occurrence ANFR est rattachée à une et une seule commune (1,1). |
| RG04 | Une occurrence ANFR est identifiée par la combinaison id_support, id_station_anfr et techno_frequence. |
| RG05 | Une commune peut être concernée par zéro, une ou plusieurs mesures QoS (0,n). |
| RG06 | Chaque mesure QoS est rattachée à une et une seule commune (1,1). |
| RG07 | Une mesure QoS est identifiée, dans le périmètre des données préparées, par la combinaison operateur, protocole, date_mesure, heure_mesure, latitude et longitude. |
| RG08 | Les données ANFR et ARCEP sont reliées indirectement par le référentiel des communes. |
| RG09 | Le rattachement communal repose sur le code INSEE des données préparées, indépendamment du résultat du contrôle de cohérence spatiale. |

Les identifiants métiers retenus sont uniques et non nuls dans les trois fichiers CSV préparés.

Aucun code INSEE des fichiers ANFR et ARCEP n'est absent du référentiel communal.

L'unicité de l'identifiant composite QoS devra être contrôlée lors de chaque nouvelle injection.

Pour le calcul des KPI, les données ANFR et ARCEP seront agrégées séparément avant leur rapprochement avec le référentiel communal, afin d'éviter la multiplication des lignes.

### 2.2. Modèle conceptuel de données (MCD)

Le MCD représente les trois entités, leurs attributs, leurs identifiants, leurs associations et leurs cardinalités.

![Modèle conceptuel de données](../docs/images/mcd.svg)

Les attributs soulignés représentent les identifiants simples ou les composantes des identifiants composites.

Les clés étrangères seront matérialisées dans le MPD conformément aux cardinalités définies dans le MCD.

### 2.3. Modèle physique de données (MPD)

Le modèle physique de données traduit le MCD en une structure relationnelle adaptée à MySQL. Il précise les tables, les types SQL, les clés primaires, les clés étrangères, les contraintes d'intégrité et les index.

![Modèle physique de données](../docs/images/mpd.svg)

Le fichier `sql/modele_mysql.mwb` contient le modèle de données et peut être ouvert dans MySQL Workbench.


## Choix techniques

##### Configuration du SGBD

| Paramètre | Choix | Justification |
|---|---|---|
| SGBD | MySQL 8.0.46 | Gestion relationnelle des données |
| Moteur de stockage | InnoDB | Transactions et intégrité référentielle |
| Encodage | utf8mb4 | Gestion des caractères Unicode |
| Collation | utf8mb4_0900_ai_ci | Comparaisons et tris insensibles à la casse et aux accents |

##### Justification des types SQL spécifiques

Les types SQL de l'ensemble des attributs sont présentés dans le diagramme MPD. Seuls les choix nécessitant une justification particulière sont détaillés ci-dessous.

| Attribut(s) | Type SQL | Justification |
|---|---|---|
| Codes INSEE | CHAR(5) | Conservation des zéros initiaux et des codes alphanumériques |
| Codes département | CHAR(2) | Conservation des codes numériques et alphanumériques |
| Code postal | CHAR(5) | Format fixe sur cinq chiffres et conservation des zéros initiaux |
| Identifiants des stations ANFR | CHAR(10) | Conservation du format source |
| Coordonnées ANFR | DOUBLE | Stockage numérique en double précision |
| Latitude ARCEP | DECIMAL(8,6) | Deux chiffres avant la virgule et six décimales pour préserver la précision des coordonnées et l'unicité de la clé composite |
| Longitude ARCEP | DECIMAL(9,6) | Trois chiffres avant la virgule et six décimales pour préserver la précision des coordonnées et l'unicité de la clé composite |
| Débits | DECIMAL(13,9) | Conservation de la précision des données préparées |
| RSRP et RSRQ | DECIMAL(5,2) | Conservation de la précision des mesures radio |
| Superficie | DECIMAL(10,4) | Conservation de la précision utile des superficies communales |

Les longueurs des champs VARCHAR ont été dimensionnées empiriquement à partir des longueurs maximales observées dans les données préparées, avec une marge de sécurité adaptée à chaque attribut pour anticiper l'évolution des libellés lors des futures collectes. Les champs CHAR respectent les longueurs fixes définies par leurs formats métiers, sans marge supplémentaire.

#### Clés primaires et étrangères

| Table | Clé primaire | Clé étrangère |
|---|---|---|
| geo_communes | code_insee | Aucune |
| anfr_site | id_support, id_station_anfr, techno_frequence | code_insee |
| arcep_qos | operateur, protocole, date_mesure, heure_mesure, latitude, longitude | code_insee |

Les identifiants métiers validés pendant la préparation des données sont conservés comme clés primaires. Aucun identifiant artificiel supplémentaire n'est introduit.

Les clés étrangères des tables anfr_site et arcep_qos référencent la clé primaire code_insee de la table geo_communes.

Les colonnes de jointure utilisent le même type SQL, le même encodage et la même collation.

#### Contraintes d'intégrité

- PRIMARY KEY : garantir l'unicité et la non-nullité des identifiants.
- FOREIGN KEY : garantir l'intégrité référentielle entre les trois tables.
- NOT NULL : garantir la présence des attributs obligatoires.
- NULL : autoriser les valeurs manquantes pour les attributs debit_dl, debit_ul, rsrp, rsrq, mcc et mnc de la table arcep_qos.
- ON DELETE RESTRICT : empêcher la suppression d'une commune référencée.
- ON UPDATE RESTRICT : empêcher la modification d'un identifiant communal référencé.
- CHECK : garantir les domaines de validité métier tout en respectant les valeurs NULL autorisées.
- CHECK sur code_postal : garantir un format composé exactement de cinq chiffres.
- Les débits nuls (0 Mbps) sont autorisés et distingués des valeurs manquantes (NULL).
- Les contraintes relatives au RSRP et au RSRQ respectent les valeurs négatives légitimes de ces indicateurs.
- Les noms des contraintes CHECK sont uniques dans le schéma MySQL et préfixés par table : chk_geo_, chk_anfr_ et chk_arcep_.

#### Index

| Table | Index | Colonne |
|---|---|---|
| anfr_site | idx_anfr_code_insee | code_insee |
| arcep_qos | idx_arcep_code_insee | code_insee |

Les index associés aux clés étrangères facilitent les jointures et les agrégations territoriales. Les clés primaires sont automatiquement indexées par MySQL.

#### Justification des choix de modélisation

- Utilisation du code département du référentiel communal pour les agrégations territoriales.
- Conservation de l'attribut statut_coherence_spatiale pour assurer la traçabilité des contrôles géographiques.
- Stockage séparé des contours géographiques au format GeoParquet afin de limiter le volume des données stockées dans MySQL.

Les autres décisions de modélisation sont justifiées dans la section 1.5.

#### Ordre de création et d'injection des tables

1. geo_communes
2. anfr_site
3. arcep_qos

La table référentielle geo_communes doit être créée et alimentée avant les tables anfr_site et arcep_qos afin de respecter les contraintes d'intégrité référentielle.


## 3. Création et administration de la base MySQL

### 3.1. Création de la base de données

La base `reseaux_mobiles_db` a été créée dans MySQL Workbench avec le compte administrateur root, à partir du script `sql/administration_mysql.sql`.

L'encodage et la collation hérités du serveur ont été vérifiés et sont conformes à la configuration définie dans le MPD.

### 3.2. Création des comptes dédiés

Le compte `reseaux_mobiles_user@localhost` a été créé depuis MySQL Workbench avec le compte administrateur root, à partir du même script d'administration.

| Privilège | Utilité |
|---|---|
| CREATE | Création des tables |
| REFERENCES | Création des clés étrangères |
| INDEX | Gestion des index |
| SELECT | Consultation et contrôles |
| INSERT | Injection des données |
| UPDATE | Actualisation des données |
| DELETE | Rechargement des données |
| ALTER | Évolution de la structure des tables |

Les privilèges sont limités à la base `reseaux_mobiles_db`. Aucun droit DROP ni privilège global d'administration n'est accordé.

Les droits attribués ont été vérifiés avec la commande SHOW GRANTS.

Le mot de passe est généré automatiquement par MySQL et ne figure ni dans les scripts SQL ni dans la documentation.

Un second compte, `reseaux_mobiles_api@localhost`, est dédié à FastAPI. Ses privilèges sont limités à la lecture (`SELECT`) des trois vues SQL d'exploitation et de leurs tables sources, conformément au principe du moindre privilège.

La séparation des comptes ETL et API est détaillée dans la [documentation FastAPI](../api/README_api.md).

**Statut : création de la base et du compte dédié validée.**

### 3.3. Création automatisée des tables

Les trois tables sont créées depuis Python via SQLAlchemy, à partir du script `sql/creation_tables.sql`.

La connexion repose sur le module `scripts/connexion_mysql.py`.

La création et la validation structurelle des tables sont intégrées à `pipeline.py`.

Les résultats des contrôles sont documentés dans [validation_pipeline.md](../docs/validation_pipeline.md).

### 3.4. Diagramme EER

Le diagramme EER a été généré par Reverse Engineering dans MySQL Workbench à partir de la base `reseaux_mobiles_db`.

Il représente la structure relationnelle effectivement implémentée dans MySQL.

![Diagramme EER](../docs/images/eer.svg)

### 3.5. Intégration automatisée des données

Les données préparées sont converties, contrôlées et injectées dans MySQL via `scripts/pipeline.py`.

L'injection est réalisée par lots de 5 000 lignes, dans l'ordre des dépendances référentielles.

L'actualisation repose sur le remplacement intégral du contenu des tables, sans modification de leur structure.

La suppression des anciennes données, l'injection et les contrôles post-injection sont regroupés dans une transaction unique garantissant la validation ou l'annulation de l'ensemble des modifications.

Les résultats de validation sont présentés dans [validation_pipeline.md](../docs/validation_pipeline.md).


## 4. Vues SQL d'exploitation

Trois vues SQL non matérialisées sont mises à disposition :

- `vue_kpi_communes` : KPI communaux et indicateurs associés.
- `vue_kpi_departements` : KPI départementaux et indicateurs associés.
- `vue_sites_radio` : localisation des supports physiques radiomobiles distincts.

Ces vues exploitent les tables existantes sans modifier le modèle physique de données ni les contraintes d'intégrité.

Leurs règles de calcul, leur structure et leurs résultats de validation sont détaillés dans la documentation [Exploitation SQL des données radiomobiles](exploitation_sql.md).
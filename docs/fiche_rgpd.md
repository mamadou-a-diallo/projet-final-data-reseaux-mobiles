# Fiche RGPD – Analyse territoriale des réseaux mobiles

## 1. Analyse du traitement

| Question | Réponse |
|---|---|
| Le traitement | Collecte, préparation, harmonisation, stockage MySQL, analyse des données ANFR, ARCEP QoS et API Géo, mise à disposition via FastAPI et exploitation dans Power BI. |
| La finalité | Identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles en France métropolitaine afin d'orienter leur déploiement. |
| La base légale | Aucune donnée directement identifiante n'a été relevée. Le risque d'identification indirecte lié aux mesures géolocalisées et horodatées ne peut toutefois être totalement exclu. Si leur caractère personnel est établi, une base légale adaptée devra être définie. |
| Les personnes concernées | Aucune personne physique identifiable n'a été identifiée. Les mesures ARCEP proviennent de campagnes techniques et non de données individuelles d'abonnés. |
| Les données d'origine | ANFR : 23 attributs. ARCEP QoS : 101 attributs. API Géo : 10 attributs. Les structures initiales sont documentées dans les notebooks de préparation. |
| Les données gardées (minimisation) | 38 attributs destinés au stockage MySQL : 13 pour ANFR, 17 pour ARCEP QoS et 8 pour API Géo. Les contours géographiques sont conservés séparément au format GeoParquet. |
| Les données retirées, et pourquoi | Suppression des attributs inutiles, redondants, entièrement vides ou non nécessaires aux analyses. Les choix sont détaillés dans le dictionnaire de données. |
| La pseudonymisation | Non réalisée, aucun identifiant personnel n'ayant été identifié dans les données retenues. |
| L'anonymisation | Aucun traitement spécifique d'anonymisation. Restitution des KPI agrégés aux niveaux communal et départemental, sans exposition des mesures QoS individuelles via l'API. |
| Qui y accède | Administrateur MySQL, compte ETL, compte API en lecture seule et clients disposant d'une clé API valide. La route cartographique communale est accessible uniquement depuis un client local, sans clé API. Les privilèges MySQL sont documentés dans [modelisation_mysql.md](../sql/modelisation_mysql.md). |
| La sécurité | Séparation des comptes MySQL, principe du moindre privilège, authentification par clé API des routes protégées, restriction locale de la route cartographique et protection des secrets dans le fichier `.env` et les livrables. |
| La durée de conservation | Conservation limitée aux besoins du projet et de sa reproductibilité. Suppression des copies devenues inutiles. Aucune durée chiffrée n'a été formalisée. |
| Les droits des personnes | Non applicables sous réserve de la qualification non personnelle des données retenues. |


### 1.1. Sécurisation des accès MySQL

Trois comptes MySQL distincts sont utilisés afin de séparer les responsabilités et de limiter les privilèges.

| Compte | Utilisation | Droits |
|---|---|---|
| `root` | Administration de MySQL et gestion des comptes | Administration |
| `reseaux_mobiles_user` | Pipeline ETL et analyses EDA | CREATE, REFERENCES, INDEX, SELECT, INSERT, UPDATE, DELETE, ALTER |
| `reseaux_mobiles_api` | Consultation des données par FastAPI | SELECT uniquement sur les trois vues SQL et leurs tables sources |

Cette séparation applique le principe du moindre privilège et protège l'intégrité de la base de données.

Les privilèges du compte API ont été vérifiés avec la commande `SHOW GRANTS`. L'utilisation effective de ce compte par FastAPI a également été validée.

### 1.2. Sécurisation de l'API REST

Les mesures de sécurité suivantes ont été mises en œuvre :

- Authentification des routes protégées par clé API via l'en-tête HTTP `X-API-Key`.
- Refus des requêtes vers les routes protégées sans clé API ou avec une clé incorrecte (HTTP 401).
- Validation des paramètres de consultation et gestion des erreurs HTTP.
- Utilisation d'un compte MySQL dédié en lecture seule.
- Mise à disposition exclusive de routes HTTP GET pour la consultation des données.
- Exécution locale de l'API sur l'adresse `127.0.0.1`, sans exposition directe sur Internet.
- Route cartographique communale accessible sans clé API, exclusivement depuis un client local (`127.0.0.1` ou `::1`).
- Refus des clients non locaux sur cette route (HTTP 403).
- Configuration des CORS permettant le chargement des contours communaux par Azure Maps depuis FastAPI.

L'API utilise HTTP sans chiffrement HTTPS dans l'environnement local du projet. Un éventuel déploiement distant nécessiterait des mesures de sécurité complémentaires, notamment le chiffrement des communications.

Les choix techniques, les mécanismes de sécurité et les résultats des tests sont détaillés dans la [documentation technique de l'API REST](../api/README_api.md).

### 1.3. Limitation des données exposées par l'API

Pour les données tabulaires, l'API exploite uniquement les trois vues SQL suivantes :

| Vue SQL | Données exposées |
|---|---|
| `vue_kpi_departements` | KPI agrégés au niveau départemental, catégories et indicateurs radio associés. |
| `vue_kpi_communes` | KPI agrégés au niveau communal, catégories et indicateurs radio associés. |
| `vue_sites_radio` | Identifiants des supports physiques distincts, coordonnées géographiques et codes territoriaux. |

La route cartographique communale restitue les contours géographiques, les identifiants territoriaux, les catégories de KPI et les informations de style cartographique. Elle n'expose aucune mesure individuelle de qualité de service ARCEP.

Aucune donnée nominative d'abonné ni aucune mesure individuelle de qualité de service ARCEP n'est exposée par l'API.

Les coordonnées géographiques exposées par `vue_sites_radio` correspondent à des infrastructures radiomobiles et non à des positions individuelles d'abonnés.

### 1.4. Protection des identifiants et des secrets

Les identifiants MySQL et la clé API sont conservés dans le fichier `.env`, exclu du versionnement Git par `.gitignore`.

Le fichier `.env` contenant les secrets réels doit également être exclu de toute archive ou de tout livrable transmis à un tiers.

Un fichier modèle `.env.example`, dépourvu de mots de passe et de clé API réelle, permet de documenter les paramètres nécessaires à la reproduction du projet.

Chaque utilisateur souhaitant reproduire le projet doit configurer ses propres comptes MySQL, mots de passe et clé API.

**Sécurisation du fichier Power BI destiné au dépôt :**

- Remplacement de la clé API réelle par la valeur fictive `VOTRE_CLE_API` dans les trois requêtes Power Query du fichier Power BI destiné au dépôt.
- Validation du fonctionnement du rapport de dépôt avec cette clé temporaire.
- Restauration de la configuration locale initiale et validation du fonctionnement du rapport Power BI principal.
- Configuration d'une clé API valide nécessaire en cas d'actualisation du rapport par un autre utilisateur.
- Remplacement de la clé fictive par une clé API valide dans les trois requêtes Power Query en cas d'actualisation des données par un autre utilisateur.

## 2. Conditions de réutilisation des données Open Data

Les licences de réutilisation des données publiques sont distinctes des obligations relatives au RGPD.

| Source | Données | Licence |
| :--- | :--- | :--- |
| ANFR | Données sur les réseaux mobiles | Licence Ouverte Etalab 2.0 |
| ARCEP | Mesures de qualité de service mobile | Licence Ouverte |
| API Géo | Données administratives, démographiques et référentiel de correspondance des codes INSEE | Licence Ouverte Etalab 2.0 |
| Contours administratifs | Géométries communales et départementales dérivées | ODbL |

Les producteurs, les sources et leurs licences sont référencés dans le README.md du projet. Les obligations d'attribution et, le cas échéant, de partage à l'identique doivent être respectées lors de la diffusion des données.

Le caractère ouvert des données ne dispense pas de vérifier leur éventuel caractère personnel ni de respecter les obligations applicables à leur réutilisation.

## 3. Conclusion

Aucune donnée personnelle directe n'a été identifiée dans les attributs retenus. Le projet porte sur l'analyse technique et territoriale des réseaux mobiles et non sur des personnes physiques.

Le risque potentiel d'identification indirecte lié aux coordonnées et horodatages des mesures ARCEP est considéré comme faible dans le contexte du projet, sans pouvoir être totalement exclu. Cette appréciation ne constitue pas une garantie d'anonymisation.

La mise à disposition de KPI territoriaux agrégés via FastAPI limite l'exposition des données détaillées.

Les mesures de sécurisation des accès MySQL et FastAPI ont été mises en œuvre et validées dans le périmètre des tests réalisés.

La protection de la clé API lors de l'intégration Power BI a été prise en compte et testée sur une copie du rapport destinée au dépôt. Un contrôle final de l'absence de secrets dans les fichiers à livrer sera effectué avant leur publication.

## 4. Références

- CNIL : https://www.cnil.fr/
- [CNIL – Définition d'une donnée personnelle](https://www.cnil.fr/fr/definition/donnee-personnelle)
- CNIL – Sécurité des API : https://www.cnil.fr/fr/securite-api-interfaces-de-programmation-applicative
- [ANFR – Données sur les réseaux mobiles](https://www.data.gouv.fr/datasets/donnees-sur-les-reseaux-mobiles)
- ARCEP : https://www.data.gouv.fr/datasets/mon-reseau-mobile
- API Géo : https://geo.api.gouv.fr/
- Découpage administratif : https://www.data.gouv.fr/datasets/decoupage-administratif-1
- Contours administratifs : https://www.data.gouv.fr/datasets/contours-administratifs
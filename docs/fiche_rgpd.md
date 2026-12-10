# Fiche RGPD – Analyse territoriale des réseaux mobiles

## 1. Analyse du traitement

| Question | Réponse |
|---|---|
| Le traitement | Collecte, préparation, harmonisation, stockage dans MySQL et analyse des données ANFR, ARCEP QoS et API Géo. |
| La finalité | Identifier les territoires présentant une pression potentielle sur les infrastructures radiomobiles en France métropolitaine afin d'orienter leur déploiement. |
| La base légale | Aucune donnée personnelle n'a été identifiée dans le périmètre retenu. Sous réserve de cette qualification, aucune base légale au sens de l'article 6 du RGPD n'est nécessaire. |
| Les personnes concernées | Aucune personne physique identifiable n'a été identifiée. Les mesures ARCEP proviennent de campagnes techniques et non de données individuelles d'abonnés. |
| Les données d'origine | ANFR : 23 attributs. ARCEP QoS : 101 attributs. API Géo : 10 attributs. Les structures initiales sont documentées dans les notebooks de préparation. |
| Les données gardées (minimisation) | 38 attributs destinés au stockage MySQL : 13 pour ANFR, 17 pour ARCEP QoS et 8 pour API Géo. Les contours géographiques sont conservés séparément au format GeoParquet. |
| Les données retirées, et pourquoi | Suppression des attributs inutiles, redondants, entièrement vides ou non nécessaires aux analyses. Les choix sont détaillés dans le dictionnaire de données. |
| La pseudonymisation | Non réalisée, aucun identifiant personnel n'ayant été identifié dans les données retenues. |
| L'anonymisation | Aucun traitement spécifique d'anonymisation. Restitution privilégiée sous forme de KPI agrégés aux niveaux communal et départemental. |
| Qui y accède | Compte administrateur root et compte dédié au pipeline, dont les privilèges sont documentés dans [modelisation_mysql.md](modelisation_mysql.md). |
| La durée de conservation | Conservation des données nécessaires au projet et à sa reproductibilité. Aucune durée spécifique au titre du RGPD n'est fixée en l'absence de données personnelles identifiées. |
| La sécurité | Protection des paramètres de connexion dans un fichier .env exclu de GitHub via .gitignore, limitation des privilèges MySQL et de l'exposition des données détaillées via FastAPI. |
| Les droits des personnes | Non applicables sous réserve du caractère non personnel des données retenues. |

## 2. Conditions de réutilisation des données Open Data

Les licences de réutilisation des données publiques sont distinctes des obligations relatives au RGPD.

| Source | Licence |
|---|---|
| ANFR – Observatoire 2G, 3G, 4G, 5G | Licence Ouverte Etalab 2.0 |
| ARCEP – Mon Réseau Mobile | Licence Ouverte |
| API Géo – Découpage administratif | Licence Ouverte |
| Contours administratifs utilisés par API Géo | Open Database License (ODbL) |

Les producteurs, les sources et leurs licences seront mentionnés dans le README.md. Les obligations d'attribution et, le cas échéant, de partage à l'identique seront respectées lors de la diffusion des données.

## 3. Conclusion

Aucune donnée personnelle directe n'a été identifiée dans les attributs retenus. Le projet porte sur l'analyse technique et territoriale des réseaux mobiles et non sur des personnes physiques. Le risque potentiel d'identification indirecte lié aux coordonnées et horodatages des mesures ARCEP est considéré comme faible dans le contexte du projet.

Les mesures de sécurisation des accès seront mises en œuvre lors des phases MySQL et FastAPI.

## 4. Références

- RGPD : https://eur-lex.europa.eu/eli/reg/2016/679/oj/fra
- CNIL : https://www.cnil.fr/
- ANFR : https://www.data.gouv.fr/datasets/observatoire-2g-3g-4g-5g
- ARCEP : https://www.data.gouv.fr/datasets/mon-reseau-mobile
- API Géo : https://geo.api.gouv.fr/
- Découpage administratif : https://www.data.gouv.fr/datasets/decoupage-administratif-1
- Contours administratifs : https://www.data.gouv.fr/datasets/contours-administratifs

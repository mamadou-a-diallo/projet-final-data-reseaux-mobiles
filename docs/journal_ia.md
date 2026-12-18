# Journal d'utilisation de l'IA

Ce journal retrace les principaux échanges avec ChatGPT, les propositions retenues et les choix écartés au cours du projet.

| Date | Prompt utilisé | Ce que j'ai gardé | Ce que j'ai refusé, et pourquoi |
| --- | --- | --- | --- |
| 09/12/2026 | P1 — Problématique : reformuler la problématique et définir les KPI métier pertinents. | L'identification des territoires présentant une pression potentielle sur les infrastructures radiomobiles pour orienter le déploiement des antennes, à partir de six KPI. | Une problématique visant à démontrer une saturation effective, faute de données sur la charge et la capacité réelle des cellules. |
| 30/11–09/12/2026 | P2 — Sources : identifier les données ouvertes exploitables et leurs possibilités de rapprochement. | Les données ANFR, les mesures QoS ARCEP et les données géographiques et démographiques API Géo. | La conservation des attributs non nécessaires, redondants ou vides, afin de privilégier les données utiles aux KPI et à l'harmonisation intersources. |
| 15–16/12/2026 | P3 — Architecture : simplifier et industrialiser la chaîne de traitement jusqu'à Power BI. | L'architecture ETL, MySQL, FastAPI et Power BI, avec deux caches en mémoire et une cartographie communale dynamique. | La multiplication des fichiers GeoJSON statiques par département et par KPI, au profit d'une génération dynamique. |
| 12–15/12/2026 | P4 — Critique : identifier les limites méthodologiques et techniques de l'analyse. | Les seuils minimaux d'effectif, les limites de représentativité QoS et les précautions d'interprétation des corrélations. | La simplification supplémentaire des contours géographiques, les performances obtenues étant acceptables sans réduction supplémentaire de leur précision. |
| 17–18/12/2026 | P5 — README : structurer et finaliser la documentation du projet. | Une documentation organisée par composant, des schémas d'architecture et une procédure de reproduction. | L'intégration détaillée des résultats métier dans le README principal, afin de conserver un document synthétique. |

L'IA a été mobilisée comme outil d'assistance ; les choix méthodologiques, l'architecture technique et la vérification des résultats ont été réalisés et validés par mes soins.
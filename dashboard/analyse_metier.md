# Analyse métier des réseaux radiomobiles

## 1. Objectif

Identifier les territoires de France métropolitaine présentant des signes potentiels d'insuffisance de couverture, de dégradation de la qualité radio ou de pression capacitaire, afin d'orienter les investigations techniques et la planification du déploiement des infrastructures radiomobiles.

L'analyse est menée à deux niveaux territoriaux : départemental pour identifier les principales situations de dégradation, puis communal pour approfondir le diagnostic local.

## 2. Méthodologie

L'analyse repose sur le croisement des six KPI démographiques et radiomobiles calculés dans MySQL : densité de population, habitants par site, débit descendant médian, débit montant médian, RSRP médian et RSRQ médian.

Les quatre indicateurs radiomobiles sont calculés tous opérateurs confondus, sur les mesures valides de la campagne ARCEP du 25 mai au 5 août 2026.

Le nombre de supports physiques ANFR correspond aux supports distincts recensés dans le périmètre territorial étudié, selon les critères de sélection retenus pour les infrastructures 4G et 5G et la situation du 12 novembre 2026.

Le script [analyse_metier.sql](../sql/analyse_metier.sql)  exploite les catégories et les seuils minimaux de mesures ARCEP valides déjà définis dans les vues SQL `vue_kpi_departements` et `vue_kpi_communes`, sans recalcul des indicateurs.

La troisième vue, `vue_sites_radio`, permet si nécessaire de vérifier les supports physiques radiomobiles.

### 2.1. Grille d'interprétation métier

| Profil | Critères d'identification |
|---|---|
| Non concluant | Données manquantes ou nombre de mesures ARCEP valides insuffisant pour le diagnostic croisé |
| Couverture potentiellement insuffisante | RSRP faible et dégradation du DL et/ou de l'UL |
| Qualité radio dégradée | RSRP satisfaisant, RSRQ faible et dégradation du DL et/ou de l'UL |
| Pression capacitaire potentielle | Habitants/site élevé, conditions radio satisfaisantes et dégradation du DL et/ou de l'UL |
| Situation satisfaisante | Débits, RSRP et RSRQ satisfaisants |
| Autres situations / signaux mixtes | Situations nécessitant une investigation complémentaire |

Les profils sont attribués selon un ordre de priorité afin d'éviter les chevauchements. Ils constituent des hypothèses d'investigation et non des diagnostics définitifs.

### 2.2. Nombre minimal de mesures ARCEP valides

| Indicateur | Département | Commune |
|---|---:|---:|
| Débit descendant | 50 | 16 |
| Débit montant | 30 | 8 |
| RSRP | 500 | 100 |
| RSRQ | 500 | 100 |

Ces seuils constituent des critères méthodologiques de classification et ne garantissent pas la représentativité des mesures.

### 2.3. Sélection des cas d'étude

- Les territoires sont regroupés par granularité, profil métier et catégorie de densité de population.
- Une présélection SQL identifie, dans chaque groupe, le territoire présentant la meilleure disponibilité de mesures ARCEP valides sur l'ensemble des quatre KPI radiomobiles, en privilégiant celui dont le KPI le moins renseigné dispose du plus grand nombre de mesures valides.
- Parmi les 39 territoires candidats obtenus, sept sont retenus pour une analyse approfondie dans Power BI : trois départements et quatre communes.
- La sélection finale privilégie la diversité des profils métier, la comparabilité des catégories de densité de population et la complémentarité entre les diagnostics départementaux et communaux.

## 3. Résultats de l'analyse territoriale

| Profil | Départements | Communes |
|---|---:|---:|
| Couverture potentiellement insuffisante | 37 | 569 |
| Qualité radio dégradée | 2 | 60 |
| Pression capacitaire potentielle | 1 | 48 |
| Situation satisfaisante | 34 | 497 |
| Autres situations / signaux mixtes | 21 | 303 |
| Non concluant | 1 | 33 269 |
| **Total** | **96** | **34 746** |

Le déficit potentiel de couverture constitue le profil de dégradation le plus fréquent parmi les territoires classifiables, aux deux niveaux territoriaux.

Au niveau départemental, 95 départements sur 96 disposent des six KPI exploitables pour appliquer intégralement la grille d'interprétation.

Au niveau communal, seulement 1 477 communes, soit 4,25 % des communes métropolitaines, disposent des six KPI exploitables pour appliquer intégralement cette grille. Les autres communes peuvent néanmoins faire l'objet d'analyses partielles.

Cet écart met en évidence l'intérêt de croiser les deux granularités territoriales.

## 4. Analyse métier départementale

Trois départements appartenant à la catégorie de densité de population « Élevé » sont retenus afin d'illustrer différentes situations radiomobiles.

### 4.1. Comparaison des indicateurs départementaux

| Indicateur | Bouches-du-Rhône | Seine-et-Marne | Haut-Rhin |
|---|---:|---:|---:|
| Densité (hab/km²) | 411 | 248 | 218 |
| Habitants par site | 958 | 1 223 | 1 357 |
| Débit DL médian (Mbps) | 227,3 | 161,0 | 103,1 |
| Débit UL médian (Mbps) | 22,5 | 12,5 | 11,2 |
| RSRP médian (dBm) | -100,8 | -106,0 | -104,7 |
| RSRQ médian (dB) | -11,0 | -12,8 | -11,0 |
| Supports physiques ANFR | 2 179 | 1 200 | 568 |
| Mesures ARCEP valides DL | 1 326 | 927 | 527 |
| Mesures ARCEP valides UL | 664 | 464 | 264 |
| Mesures ARCEP valides RSRP | 13 135 | 9 071 | 5 150 |
| Mesures ARCEP valides RSRQ | 13 155 | 9 079 | 5 152 |

### 4.2. Bouches-du-Rhône (13) — Situation satisfaisante

![Diagnostic départemental des Bouches-du-Rhône](../docs/images/Analyse_dept_Bouches-du-Rhone-13.png)

*Figure 1 — Répartition départementale du débit descendant médian et profil radio et démographique des Bouches-du-Rhône.*

**Interprétation métier :** malgré une densité démographique élevée, les Bouches-du-Rhône présentent un débit descendant médian élevé, un débit montant modéré et des conditions radio satisfaisantes selon les seuils retenus. Le département compte 2 179 supports physiques ANFR et présente un ratio habitants par site modéré.

**Recommandation :** utiliser ce département comme référence comparative, maintenir le suivi des performances et approfondir l'analyse des éventuelles disparités communales.

### 4.3. Seine-et-Marne (77) — Couverture potentiellement insuffisante

![Diagnostic départemental de Seine-et-Marne](../docs/images/Analyse_dept_Seine-et-Marne-77.png)

*Figure 2 — Répartition départementale du RSRP médian et profil radio et démographique de Seine-et-Marne.*

**Interprétation métier :** la dégradation du RSRP et du RSRQ, associée à un débit montant faible et à un ratio habitants par site élevé, suggère une insuffisance potentielle de couverture et de qualité radio malgré la présence de 1 200 supports physiques.

**Recommandation :** identifier les communes les plus défavorisées, investiguer leur couverture radio et envisager des actions d'optimisation ou de densification si les insuffisances sont confirmées.

### 4.4. Haut-Rhin (68) — Pression capacitaire potentielle

![Diagnostic départemental du Haut-Rhin](../docs/images/Analyse_dept_Haut-Rhin_68.png)

*Figure 3 — Répartition départementale du débit montant médian et profil radio et démographique du Haut-Rhin.*

**Interprétation métier :** le Haut-Rhin présente un ratio habitants par site élevé, un débit montant faible et des conditions radio modérées. Cette combinaison, associée aux 568 supports physiques recensés, oriente l'investigation vers une éventuelle limitation capacitaire.

**Recommandation :** analyser les communes concernées, vérifier les ressources radio disponibles et la charge réseau, puis étudier les possibilités d'augmentation de capacité si nécessaire.

## 5. Analyse métier communale

L'analyse communale approfondit le diagnostic départemental à l'aide de la navigation Drillthrough de Power BI.

Les quatre communes retenues appartiennent à la catégorie de densité de population « Très élevé ».

### 5.1. Comparaison des indicateurs communaux

| Indicateur | Marseille | Claye-Souilly | Saint-Louis | Châteauneuf-les-Martigues |
|---|---:|---:|---:|---:|
| Densité (hab/km²) | 3 724 | 886 | 1 328 | 574 |
| Habitants par site | 1 083 | 2 226 | 1 900 | 839 |
| Débit DL médian (Mbps) | 188,6 | 52,8 | 80,6 | 410,4 |
| Débit UL médian (Mbps) | 22,9 | 7,1 | 9,4 | 48,9 |
| RSRP médian (dBm) | -98,0 | -109,2 | -104,3 | -99,0 |
| RSRQ médian (dB) | -11,7 | -12,6 | -11,3 | -9,3 |
| Supports physiques ANFR | 818 | 6 | 12 | 22 |
| Mesures ARCEP valides DL | 575 | 80 | 96 | 15 |
| Mesures ARCEP valides UL | 288 | 40 | 48 | 8 |
| Mesures ARCEP valides RSRP | 5 718 | 794 | 958 | 159 |
| Mesures ARCEP valides RSRQ | 5 719 | 794 | 958 | 159 |

### 5.2. Marseille (13055) — Situation satisfaisante

![Diagnostic communal de Marseille](../docs/images/Analyse_Marseille-13055.png)

*Figure 4 — Densité de population, répartition des supports radiomobiles et profil des six KPI de Marseille.*

**Interprétation métier :** malgré une forte densité démographique et un ratio habitants par site élevé, Marseille présente des conditions radio et des débits médians satisfaisants. La commune compte 818 supports physiques ANFR.

**Recommandation :** utiliser Marseille comme référence comparative en zone dense et maintenir une surveillance des performances réseau.

### 5.3. Claye-Souilly (77118) — Couverture potentiellement insuffisante

![Diagnostic communal de Claye-Souilly](../docs/images/Analyse_Claye-souilly-77118.png)

*Figure 5 — Répartition du RSRP médian, localisation des supports radiomobiles et profil des six KPI de Claye-Souilly.*

**Interprétation métier :** la faiblesse simultanée du RSRP, du RSRQ et des débits, associée à un ratio de 2 226 habitants par site et à six supports physiques recensés, suggère une insuffisance potentielle de couverture et de qualité radio, éventuellement accentuée par une pression capacitaire.

**Recommandation :** réaliser un audit de couverture, vérifier les azimuts, les tilts et les bilans de liaison, puis envisager une densification des infrastructures si les insuffisances sont confirmées.

### 5.4. Saint-Louis (68297) — Pression capacitaire potentielle

![Diagnostic communal de Saint-Louis](../docs/images/Analyse_Saint-Louis-68297.png)

*Figure 6 — Répartition du débit descendant médian, localisation des supports radiomobiles et profil des six KPI de Saint-Louis.*

**Interprétation métier :** les débits restent faibles malgré des conditions radio modérées, un ratio de 1 900 habitants par site et la présence de 12 supports physiques. Cette combinaison oriente l'investigation vers une limitation capacitaire potentielle.

**Recommandation :** analyser la charge radio, l'utilisation des PRB, le nombre d'utilisateurs actifs et la capacité du réseau de transport. Envisager une augmentation de capacité si le diagnostic est confirmé.

### 5.5. Châteauneuf-les-Martigues (13026) — Diagnostic non concluant

![Diagnostic communal de Châteauneuf-les-Martigues](../docs/images/Analyse_Chateauneuf-les-Martigues-13026.png)

*Figure 7 — Débit descendant médian associé à un nombre insuffisant de mesures ARCEP valides malgré des indicateurs radio favorables.*

**Interprétation métier :** malgré la présence de 22 supports physiques et des indicateurs radio favorables, le débit descendant médian repose sur seulement 15 mesures ARCEP valides, contre un seuil minimal de 16. Le diagnostic croisé complet n'est donc pas concluant.

**Recommandation :** compléter les mesures de débit descendant avant toute décision de déploiement. La coloration grise traduit un nombre insuffisant de mesures valides et non une mauvaise performance radio.

### 5.6. Apport de l'analyse à deux niveaux territoriaux

| Département | Commune | Constat |
|---|---|---|
| Bouches-du-Rhône | Marseille | Concordance des situations satisfaisantes aux deux granularités |
| Seine-et-Marne | Claye-Souilly | Dégradation de couverture plus marquée à l'échelle communale |
| Haut-Rhin | Saint-Louis | Concordance des signes de pression capacitaire potentielle |
| Bouches-du-Rhône | Châteauneuf-les-Martigues | Situation départementale satisfaisante mais diagnostic communal non concluant |

L'analyse départementale permet d'orienter les investigations à grande échelle, tandis que l'analyse communale permet de préciser les situations locales. Un profil départemental ne doit toutefois pas être extrapolé à l'ensemble de ses communes.

## 6. Limites de l'analyse

- Représentativité géographique et temporelle limitée des mesures ARCEP.
- Hétérogénéité du nombre de mesures ARCEP valides selon les territoires.
- Les médianes DL, UL, RSRP et RSRQ sont calculées tous opérateurs confondus et peuvent masquer des disparités de performance entre opérateurs.
- Absence de distinction fiable des technologies dans les KPI radiomobiles retenus.
- Absence de compteurs de charge et de trafic réels permettant de confirmer une saturation.
- Décalage temporel entre la campagne ARCEP et le référentiel ANFR.
- Le nombre de supports physiques ANFR correspond à des infrastructures physiques distinctes et ne représente pas nécessairement le nombre de sites radio effectifs, de stations actives ou de cellules. Un même support peut accueillir plusieurs opérateurs, technologies et équipements.
- Le nombre de supports physiques ANFR ne renseigne pas directement sur la capacité radio réelle disponible.
- Le ratio habitants par site, calculé à partir du nombre de supports physiques ANFR, constitue un indicateur démographique indirect de pression potentielle et non une mesure du trafic ou de la charge réseau.
- Les supports desservant un territoire depuis les communes voisines ne sont pas pris en compte dans ce ratio territorial.
- Les catégories de densité constituent des repères comparatifs, sans garantir une stricte comparabilité des territoires.

Les recommandations proposées doivent donc être confirmées par des investigations techniques complémentaires.

## 7. Conclusions et recommandations métier

Le croisement des six KPI permet d'identifier différentes situations radiomobiles et d'orienter les investigations nécessaires à la planification du déploiement des infrastructures.

Une forte densité de population ne se traduit pas systématiquement par une dégradation des performances. L'analyse combinée des débits, du RSRP, du RSRQ et du contexte démographique permet de distinguer des hypothèses de couverture insuffisante, de dégradation de qualité radio ou de pression capacitaire.

L'outil développé constitue ainsi une aide à la décision pour :

- Prioriser les investigations de couverture radio.
- Identifier les territoires présentant des signes de pression capacitaire potentielle.
- Orienter les études d'optimisation, d'augmentation de capacité et de densification des infrastructures.
- Identifier les territoires nécessitant une collecte complémentaire de mesures.
- Affiner les diagnostics départementaux à l'échelle communale.

L'analyse ne permet pas de confirmer une saturation réseau, mais fournit une première orientation territoriale pour la planification et les investigations radiomobiles.


## 8. Perspectives d'amélioration

L'étude pourrait être approfondie en intégrant un troisième niveau d'analyse par opérateur mobile, accessible par exploration détaillée (Drillthrough) dans Power BI : département → commune → opérateur.

Sous réserve de disposer des données nécessaires, cette évolution permettrait d'intégrer :

- La configuration réelle des sites radio : technologies, bandes de fréquences, largeurs de bande, sectorisation, azimuts et tilts des antennes.
- Les données de trafic et de charge radio : volume de données, taux d'utilisation des ressources radio (PRB), nombre d'utilisateurs actifs et variations horaires du trafic.
- Les KPI radio et QoS propres à chaque opérateur, issus des compteurs OMC/OSS et des campagnes de mesures terrain.
- La capacité réelle des infrastructures et les éventuelles limitations du réseau de transport (backhaul).

Ces données complémentaires permettraient d'affiner les diagnostics, de mieux distinguer les problèmes de couverture, d'interférences et de capacité, puis de confirmer ou d'infirmer les hypothèses formulées dans cette étude.

L'objectif serait ainsi de passer d'un outil d'identification des territoires présentant une pression potentielle à un outil d'aide à la décision pour l'optimisation et la planification des réseaux radiomobiles par opérateur.
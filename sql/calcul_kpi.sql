
-- Exploitation SQL des données radiomobiles
-- Projet : Analyse territoriale des réseaux mobiles

-- Sélection de la base de données
USE reseaux_mobiles_db;

-- ----------------------------------------------------------------
-- 3.1. Densité de population (hab/km²)
-- Objectif : identifier les territoires à forte concentration de population.
-- Formule : population / superficie en km².
-- ----------------------------------------------------------------

-- ----------------------------------------------------------------
-- 3.1.1. Calcul au niveau communal
-- Formule : population / superficie en km².
-- ----------------------------------------------------------------

SELECT
    -- Identification du territoire
    code_insee,
    nom_commune,
    code_departement,

    -- Données nécessaires au calcul du KPI
    population,
    surface_km2,

    -- Calcul de la densité, sécurisé contre la division par zéro
    -- Arrondi du résultat à deux décimales
    ROUND(
        population / NULLIF(surface_km2, 0), 2
    ) AS densite_population

-- Utilisation du référentiel communal
FROM geo_communes

-- Classement des communes par densité décroissante
ORDER BY densite_population DESC;


-- ----------------------------------------------------------------
-- 3.1.2. Calcul au niveau départemental
-- Formule : population totale / superficie totale en km².
-- ----------------------------------------------------------------

SELECT
    -- Identification du territoire
    code_departement,
    nom_departement,

    -- Agrégation des populations et superficies communales
    SUM(population) AS population,
    SUM(surface_km2) AS surface_km2,

    -- Calcul de la densité départementale
    -- Protection contre la division par zéro et arrondi à deux décimales
    ROUND(
        SUM(population) / NULLIF(SUM(surface_km2), 0), 2
    ) AS densite_population

-- Utilisation du référentiel communal
FROM geo_communes

-- Agrégation des données à l'échelle départementale
GROUP BY code_departement, nom_departement

-- Classement des départements par densité décroissante
ORDER BY densite_population DESC;



-- ----------------------------------------------------------------
-- 3.2. Habitants par site mobile (hab/site)
-- Objectif : identifier la concentration de population par support physique.
-- Formule : population / nombre de supports physiques opérationnels distincts.
-- ----------------------------------------------------------------

-- ----------------------------------------------------------------
-- 3.2.1. Calcul au niveau communal
-- Formule : population communale / supports distincts de la commune.
-- ----------------------------------------------------------------

-- Agrégation des supports physiques distincts par commune
WITH supports_communes AS (

    SELECT
        code_insee,
        COUNT(DISTINCT id_support) AS nb_supports

    -- Utilisation des installations radio opérationnelles préparées
    FROM anfr_site

    -- Agrégation à l'échelle communale
    GROUP BY code_insee
)

SELECT
    -- Identification du territoire
    g.code_insee,
    g.nom_commune,
    g.code_departement,

    -- Population communale
    g.population,

    -- Nombre de supports, égal à zéro en l'absence de support
    IFNULL(s.nb_supports, 0) AS nb_supports,

    -- Calcul du KPI avec protection contre la division par zéro
    -- Arrondi du résultat à deux décimales
    ROUND(
        g.population / NULLIF(s.nb_supports, 0), 2
    ) AS habitants_par_site

-- Utilisation du référentiel communal
FROM geo_communes g

-- Rapprochement avec les supports préalablement agrégés
-- Conservation des communes sans support
LEFT JOIN supports_communes s
    ON g.code_insee = s.code_insee

-- Classement décroissant du nombre d'habitants par site
ORDER BY habitants_par_site DESC;

-- ----------------------------------------------------------------
-- 3.2.2. Calcul au niveau départemental
-- Formule : population totale / supports distincts du département.
-- ----------------------------------------------------------------

-- Agrégation indépendante de la population départementale
WITH population_departements AS (

    SELECT
        code_departement,
        nom_departement,
        SUM(population) AS population

    -- Utilisation du référentiel communal
    FROM geo_communes

    -- Agrégation à l'échelle départementale
    GROUP BY code_departement, nom_departement
),

-- Agrégation indépendante des supports physiques distincts
supports_departements AS (

    SELECT
        g.code_departement,
        COUNT(DISTINCT a.id_support) AS nb_supports

    -- Utilisation des installations radio opérationnelles préparées
    FROM anfr_site a

    -- Rattachement départemental via le référentiel communal
    INNER JOIN geo_communes g
        ON a.code_insee = g.code_insee

    -- Agrégation à l'échelle départementale
    GROUP BY g.code_departement
)

SELECT
    -- Identification du territoire
    p.code_departement,
    p.nom_departement,

    -- Population départementale
    p.population,

    -- Nombre de supports, égal à zéro en l'absence de support
    IFNULL(s.nb_supports, 0) AS nb_supports,

    -- Calcul du KPI avec protection contre la division par zéro
    -- Arrondi du résultat à deux décimales
    ROUND(
        p.population / NULLIF(s.nb_supports, 0), 2
    ) AS habitants_par_site

-- Utilisation des populations préalablement agrégées
FROM population_departements p

-- Rapprochement des deux agrégations départementales
-- Conservation de tous les départements
LEFT JOIN supports_departements s
    ON p.code_departement = s.code_departement

-- Classement décroissant du nombre d'habitants par site
ORDER BY habitants_par_site DESC;

-- ----------------------------------------------------------------
-- 3.3 et 3.4. Débits descendant et montant médians (Mbps)
-- Objectif : identifier les territoires présentant des performances
-- de téléchargement ou d'émission de données mobiles dégradées.
-- Formule : médiane des mesures de débit valides.
-- ----------------------------------------------------------------

-- ----------------------------------------------------------------
-- 3.3.1 et 3.4.1. Calcul au niveau communal
-- ----------------------------------------------------------------

-- Sélection des mesures de débit valides
WITH mesures_communes AS (

    SELECT
        code_insee,
        protocole,

        -- Sélection du débit correspondant au protocole
        CASE
            WHEN protocole = 'DOWNLOAD' THEN debit_dl
            WHEN protocole = 'UPLOAD' THEN debit_ul
        END AS debit

    FROM arcep_qos

    -- Exclusion des valeurs NULL et conservation des débits nuls
    WHERE (protocole = 'DOWNLOAD' AND debit_dl IS NOT NULL)
       OR (protocole = 'UPLOAD' AND debit_ul IS NOT NULL)
),

-- Classement des mesures par commune et protocole
mesures_classees AS (

    SELECT
        code_insee,
        protocole,
        debit,

        -- Attribution d'un rang selon le débit croissant
        ROW_NUMBER() OVER (
            PARTITION BY code_insee, protocole
            ORDER BY debit
        ) AS rang,

        -- Nombre total de mesures valides par commune et protocole
        COUNT(*) OVER (
            PARTITION BY code_insee, protocole
        ) AS nb_mesures

    FROM mesures_communes
),

-- Calcul des médianes DL et UL par commune
medianes_communes AS (

    SELECT
        code_insee,

        -- Débit descendant médian
        ROUND(
            AVG(CASE WHEN protocole = 'DOWNLOAD' THEN debit END), 2
        ) AS debit_dl_median,

        -- Nombre de mesures DL valides
        MAX(
            CASE WHEN protocole = 'DOWNLOAD' THEN nb_mesures END
        ) AS nb_mesures_dl,

        -- Débit montant médian
        ROUND(
            AVG(CASE WHEN protocole = 'UPLOAD' THEN debit END), 2
        ) AS debit_ul_median,

        -- Nombre de mesures UL valides
        MAX(
            CASE WHEN protocole = 'UPLOAD' THEN nb_mesures END
        ) AS nb_mesures_ul

    FROM mesures_classees

    -- Sélection du ou des rangs centraux
    -- Effectif impair : une valeur centrale
    -- Effectif pair : deux valeurs centrales
    WHERE rang IN (
        (nb_mesures + 1) DIV 2,
        (nb_mesures + 2) DIV 2
    )

    -- Agrégation à l'échelle communale
    GROUP BY code_insee
)

SELECT
    -- Identification du territoire
    g.code_insee,
    g.nom_commune,
    g.code_departement,

    -- Débit descendant médian et effectif associé
    m.debit_dl_median,
    IFNULL(m.nb_mesures_dl, 0) AS nb_mesures_dl,

    -- Débit montant médian et effectif associé
    m.debit_ul_median,
    IFNULL(m.nb_mesures_ul, 0) AS nb_mesures_ul

-- Utilisation du référentiel communal
FROM geo_communes g

-- Conservation des communes sans mesure QoS valide
LEFT JOIN medianes_communes m
    ON g.code_insee = m.code_insee

-- Classement par code INSEE
ORDER BY g.code_insee;


-- ----------------------------------------------------------------
-- 3.3.2 et 3.4.2. Calcul au niveau départemental
-- ----------------------------------------------------------------

-- Sélection des mesures de débit valides
WITH mesures_departements AS (

    SELECT
        g.code_departement,
        q.protocole,

        -- Sélection du débit correspondant au protocole
        CASE
            WHEN q.protocole = 'DOWNLOAD' THEN q.debit_dl
            WHEN q.protocole = 'UPLOAD' THEN q.debit_ul
        END AS debit

    FROM arcep_qos q

    -- Rattachement départemental via le référentiel communal
    INNER JOIN geo_communes g
        ON q.code_insee = g.code_insee

    -- Exclusion des valeurs NULL et conservation des débits nuls
    WHERE (q.protocole = 'DOWNLOAD' AND q.debit_dl IS NOT NULL)
       OR (q.protocole = 'UPLOAD' AND q.debit_ul IS NOT NULL)
),

-- Classement des mesures par département et protocole
mesures_classees AS (

    SELECT
        code_departement,
        protocole,
        debit,

        -- Attribution d'un rang selon le débit croissant
        ROW_NUMBER() OVER (
            PARTITION BY code_departement, protocole
            ORDER BY debit
        ) AS rang,

        -- Nombre total de mesures valides par département et protocole
        COUNT(*) OVER (
            PARTITION BY code_departement, protocole
        ) AS nb_mesures

    FROM mesures_departements
),

-- Calcul des médianes DL et UL par département
medianes_departements AS (

    SELECT
        code_departement,

        -- Débit descendant médian
        ROUND(
            AVG(CASE WHEN protocole = 'DOWNLOAD' THEN debit END), 2
        ) AS debit_dl_median,

        -- Nombre de mesures DL valides
        MAX(
            CASE WHEN protocole = 'DOWNLOAD' THEN nb_mesures END
        ) AS nb_mesures_dl,

        -- Débit montant médian
        ROUND(
            AVG(CASE WHEN protocole = 'UPLOAD' THEN debit END), 2
        ) AS debit_ul_median,

        -- Nombre de mesures UL valides
        MAX(
            CASE WHEN protocole = 'UPLOAD' THEN nb_mesures END
        ) AS nb_mesures_ul

    FROM mesures_classees

    -- Sélection du ou des rangs centraux
    WHERE rang IN (
        (nb_mesures + 1) DIV 2,
        (nb_mesures + 2) DIV 2
    )

    -- Agrégation à l'échelle départementale
    GROUP BY code_departement
),

-- Constitution du référentiel départemental
referentiel_departements AS (

    SELECT DISTINCT
        code_departement,
        nom_departement

    FROM geo_communes
)

SELECT
    -- Identification du territoire
    g.code_departement,
    g.nom_departement,

    -- Débit descendant médian et effectif associé
    m.debit_dl_median,
    IFNULL(m.nb_mesures_dl, 0) AS nb_mesures_dl,

    -- Débit montant médian et effectif associé
    m.debit_ul_median,
    IFNULL(m.nb_mesures_ul, 0) AS nb_mesures_ul

-- Utilisation du référentiel départemental
FROM referentiel_departements g

-- Conservation des départements sans mesure QoS valide
LEFT JOIN medianes_departements m
    ON g.code_departement = m.code_departement

-- Classement par code départemental
ORDER BY g.code_departement;


-- ----------------------------------------------------------------
-- 3.5 et 3.6. RSRP médian (dBm) et RSRQ médian (dB)
-- Objectif : caractériser les conditions de couverture et de qualité
-- radio afin de contextualiser les performances DL et UL.
-- Formule : médiane des mesures radio valides, tous protocoles
-- et tous opérateurs confondus.
-- ----------------------------------------------------------------

-- ----------------------------------------------------------------
-- 3.5.1 et 3.6.1. Calcul au niveau communal
-- ----------------------------------------------------------------

-- Sélection indépendante des mesures RSRP et RSRQ valides
WITH mesures_communes AS (

    SELECT
        code_insee,
        'RSRP' AS indicateur,
        rsrp AS valeur

    FROM arcep_qos

    -- Exclusion des valeurs RSRP manquantes
    WHERE rsrp IS NOT NULL

    -- Regroupement des observations sans suppression des valeurs identiques
    UNION ALL

    SELECT
        code_insee,
        'RSRQ' AS indicateur,
        rsrq AS valeur

    FROM arcep_qos

    -- Exclusion des valeurs RSRQ manquantes
    WHERE rsrq IS NOT NULL
),

-- Classement des mesures par commune et indicateur radio
mesures_classees AS (

    SELECT
        code_insee,
        indicateur,
        valeur,

        -- Attribution d'un rang selon la valeur croissante
        ROW_NUMBER() OVER (
            PARTITION BY code_insee, indicateur
            ORDER BY valeur
        ) AS rang,

        -- Nombre total de mesures valides par commune et indicateur
        COUNT(*) OVER (
            PARTITION BY code_insee, indicateur
        ) AS nb_mesures

    FROM mesures_communes
),

-- Calcul des médianes RSRP et RSRQ par commune
medianes_communes AS (

    SELECT
        code_insee,

        -- RSRP médian
        ROUND(
            AVG(CASE WHEN indicateur = 'RSRP' THEN valeur END), 2
        ) AS rsrp_median,

        -- Nombre de mesures RSRP valides
        MAX(
            CASE WHEN indicateur = 'RSRP' THEN nb_mesures END
        ) AS nb_mesures_rsrp,

        -- RSRQ médian
        ROUND(
            AVG(CASE WHEN indicateur = 'RSRQ' THEN valeur END), 2
        ) AS rsrq_median,

        -- Nombre de mesures RSRQ valides
        MAX(
            CASE WHEN indicateur = 'RSRQ' THEN nb_mesures END
        ) AS nb_mesures_rsrq

    FROM mesures_classees

    -- Sélection du ou des rangs centraux
    -- Effectif impair : une valeur centrale
    -- Effectif pair : deux valeurs centrales
    WHERE rang IN (
        (nb_mesures + 1) DIV 2,
        (nb_mesures + 2) DIV 2
    )

    -- Agrégation à l'échelle communale
    GROUP BY code_insee
)

SELECT
    -- Identification du territoire
    g.code_insee,
    g.nom_commune,
    g.code_departement,

    -- RSRP médian et effectif associé
    m.rsrp_median,
    IFNULL(m.nb_mesures_rsrp, 0) AS nb_mesures_rsrp,

    -- RSRQ médian et effectif associé
    m.rsrq_median,
    IFNULL(m.nb_mesures_rsrq, 0) AS nb_mesures_rsrq

-- Utilisation du référentiel communal
FROM geo_communes g

-- Conservation des communes sans mesure radio valide
LEFT JOIN medianes_communes m
    ON g.code_insee = m.code_insee

-- Classement par code INSEE
ORDER BY g.code_insee;


-- ----------------------------------------------------------------
-- 3.5.2 et 3.6.2. Calcul au niveau départemental
-- ----------------------------------------------------------------

-- Sélection indépendante des mesures RSRP et RSRQ valides
WITH mesures_departements AS (

    SELECT
        g.code_departement,
        'RSRP' AS indicateur,
        q.rsrp AS valeur

    FROM arcep_qos q

    -- Rattachement départemental via le référentiel communal
    INNER JOIN geo_communes g
        ON q.code_insee = g.code_insee

    -- Exclusion des valeurs RSRP manquantes
    WHERE q.rsrp IS NOT NULL

    -- Regroupement des observations sans suppression des valeurs identiques
    UNION ALL

    SELECT
        g.code_departement,
        'RSRQ' AS indicateur,
        q.rsrq AS valeur

    FROM arcep_qos q

    -- Rattachement départemental via le référentiel communal
    INNER JOIN geo_communes g
        ON q.code_insee = g.code_insee

    -- Exclusion des valeurs RSRQ manquantes
    WHERE q.rsrq IS NOT NULL
),

-- Classement des mesures par département et indicateur radio
mesures_classees AS (

    SELECT
        code_departement,
        indicateur,
        valeur,

        -- Attribution d'un rang selon la valeur croissante
        ROW_NUMBER() OVER (
            PARTITION BY code_departement, indicateur
            ORDER BY valeur
        ) AS rang,

        -- Nombre total de mesures valides par département et indicateur
        COUNT(*) OVER (
            PARTITION BY code_departement, indicateur
        ) AS nb_mesures

    FROM mesures_departements
),

-- Calcul des médianes RSRP et RSRQ par département
medianes_departements AS (

    SELECT
        code_departement,

        -- RSRP médian
        ROUND(
            AVG(CASE WHEN indicateur = 'RSRP' THEN valeur END), 2
        ) AS rsrp_median,

        -- Nombre de mesures RSRP valides
        MAX(
            CASE WHEN indicateur = 'RSRP' THEN nb_mesures END
        ) AS nb_mesures_rsrp,

        -- RSRQ médian
        ROUND(
            AVG(CASE WHEN indicateur = 'RSRQ' THEN valeur END), 2
        ) AS rsrq_median,

        -- Nombre de mesures RSRQ valides
        MAX(
            CASE WHEN indicateur = 'RSRQ' THEN nb_mesures END
        ) AS nb_mesures_rsrq

    FROM mesures_classees

    -- Sélection du ou des rangs centraux
    -- Effectif impair : une valeur centrale
    -- Effectif pair : deux valeurs centrales
    WHERE rang IN (
        (nb_mesures + 1) DIV 2,
        (nb_mesures + 2) DIV 2
    )

    -- Agrégation à l'échelle départementale
    GROUP BY code_departement
),

-- Constitution du référentiel départemental
referentiel_departements AS (

    SELECT DISTINCT
        code_departement,
        nom_departement

    FROM geo_communes
)

SELECT
    -- Identification du territoire
    g.code_departement,
    g.nom_departement,

    -- RSRP médian et effectif associé
    m.rsrp_median,
    IFNULL(m.nb_mesures_rsrp, 0) AS nb_mesures_rsrp,

    -- RSRQ médian et effectif associé
    m.rsrq_median,
    IFNULL(m.nb_mesures_rsrq, 0) AS nb_mesures_rsrq

-- Utilisation du référentiel départemental
FROM referentiel_departements g

-- Conservation des départements sans mesure radio valide
LEFT JOIN medianes_departements m
    ON g.code_departement = m.code_departement

-- Classement par code départemental
ORDER BY g.code_departement;

-- ----------------------------------------------------------------
-- 4. Consolidation territoriale et vues SQL
-- Objectif : consolider les six KPI et les effectifs associés
-- pour leur exploitation dans Python, FastAPI et Power BI.
-- ----------------------------------------------------------------

-- ----------------------------------------------------------------
-- 4.1. Vue consolidée des KPI au niveau communal
-- Intégration des catégories et des indicateurs de contextualisation
-- radio spécifiques aux protocoles DOWNLOAD et UPLOAD.
-- ----------------------------------------------------------------

CREATE OR REPLACE SQL SECURITY INVOKER VIEW vue_kpi_communes AS

-- Agrégation des supports physiques distincts par commune
WITH supports_communes AS (

    SELECT
        code_insee,
        COUNT(DISTINCT id_support) AS nb_supports

    FROM anfr_site
    GROUP BY code_insee
),

-- Sélection indépendante des mesures QoS valides
mesures_communes AS (

    -- Débits DL et UL : conservation des débits nuls
    SELECT
        code_insee,
        protocole AS indicateur,
        CASE
            WHEN protocole = 'DOWNLOAD' THEN debit_dl
            WHEN protocole = 'UPLOAD' THEN debit_ul
        END AS valeur

    FROM arcep_qos

    WHERE (protocole = 'DOWNLOAD' AND debit_dl IS NOT NULL)
       OR (protocole = 'UPLOAD' AND debit_ul IS NOT NULL)

    UNION ALL

    -- RSRP global : tous protocoles confondus
    SELECT
        code_insee,
        'RSRP' AS indicateur,
        rsrp AS valeur

    FROM arcep_qos
    WHERE rsrp IS NOT NULL

    UNION ALL

    -- RSRQ global : tous protocoles confondus
    SELECT
        code_insee,
        'RSRQ' AS indicateur,
        rsrq AS valeur

    FROM arcep_qos
    WHERE rsrq IS NOT NULL

    UNION ALL

    -- RSRP spécifique DL/UL : paires débit/RSRP valides
    SELECT
        code_insee,
        CASE
            WHEN protocole = 'DOWNLOAD' THEN 'RSRP_DL'
            WHEN protocole = 'UPLOAD' THEN 'RSRP_UL'
        END AS indicateur,
        rsrp AS valeur

    FROM arcep_qos

    WHERE rsrp IS NOT NULL
      AND (
          (protocole = 'DOWNLOAD' AND debit_dl IS NOT NULL)
          OR
          (protocole = 'UPLOAD' AND debit_ul IS NOT NULL)
      )

    UNION ALL

    -- RSRQ spécifique DL/UL : paires débit/RSRQ valides
    SELECT
        code_insee,
        CASE
            WHEN protocole = 'DOWNLOAD' THEN 'RSRQ_DL'
            WHEN protocole = 'UPLOAD' THEN 'RSRQ_UL'
        END AS indicateur,
        rsrq AS valeur

    FROM arcep_qos

    WHERE rsrq IS NOT NULL
      AND (
          (protocole = 'DOWNLOAD' AND debit_dl IS NOT NULL)
          OR
          (protocole = 'UPLOAD' AND debit_ul IS NOT NULL)
      )
),

-- Classement des mesures par commune et indicateur
mesures_classees AS (

    SELECT
        code_insee,
        indicateur,
        valeur,

        -- Attribution d'un rang selon la valeur croissante
        ROW_NUMBER() OVER (
            PARTITION BY code_insee, indicateur
            ORDER BY valeur
        ) AS rang,

        -- Nombre total de mesures valides
        COUNT(*) OVER (
            PARTITION BY code_insee, indicateur
        ) AS nb_mesures

    FROM mesures_communes
),

-- Calcul des médianes et de leurs effectifs associés
medianes_communes AS (

    SELECT
        code_insee,

        -- Débit descendant médian
        ROUND(AVG(CASE
            WHEN indicateur = 'DOWNLOAD' THEN valeur
        END), 2) AS debit_dl_median,

        MAX(CASE
            WHEN indicateur = 'DOWNLOAD' THEN nb_mesures
        END) AS nb_mesures_dl,

        -- Débit montant médian
        ROUND(AVG(CASE
            WHEN indicateur = 'UPLOAD' THEN valeur
        END), 2) AS debit_ul_median,

        MAX(CASE
            WHEN indicateur = 'UPLOAD' THEN nb_mesures
        END) AS nb_mesures_ul,

        -- RSRP global médian
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRP' THEN valeur
        END), 2) AS rsrp_median,

        MAX(CASE
            WHEN indicateur = 'RSRP' THEN nb_mesures
        END) AS nb_mesures_rsrp,

        -- RSRQ global médian
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRQ' THEN valeur
        END), 2) AS rsrq_median,

        MAX(CASE
            WHEN indicateur = 'RSRQ' THEN nb_mesures
        END) AS nb_mesures_rsrq,

        -- RSRP spécifique DOWNLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRP_DL' THEN valeur
        END), 2) AS rsrp_dl_median,

        MAX(CASE
            WHEN indicateur = 'RSRP_DL' THEN nb_mesures
        END) AS nb_mesures_rsrp_dl,

        -- RSRQ spécifique DOWNLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRQ_DL' THEN valeur
        END), 2) AS rsrq_dl_median,

        MAX(CASE
            WHEN indicateur = 'RSRQ_DL' THEN nb_mesures
        END) AS nb_mesures_rsrq_dl,

        -- RSRP spécifique UPLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRP_UL' THEN valeur
        END), 2) AS rsrp_ul_median,

        MAX(CASE
            WHEN indicateur = 'RSRP_UL' THEN nb_mesures
        END) AS nb_mesures_rsrp_ul,

        -- RSRQ spécifique UPLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRQ_UL' THEN valeur
        END), 2) AS rsrq_ul_median,

        MAX(CASE
            WHEN indicateur = 'RSRQ_UL' THEN nb_mesures
        END) AS nb_mesures_rsrq_ul

    FROM mesures_classees

    -- Sélection du ou des rangs centraux
    -- Effectif impair : une valeur centrale
    -- Effectif pair : deux valeurs centrales
    WHERE rang IN (
        (nb_mesures + 1) DIV 2,
        (nb_mesures + 2) DIV 2
    )

    GROUP BY code_insee
),

-- Consolidation des KPI et des indicateurs radio spécifiques
kpi_communes AS (

    SELECT
        -- Identification du territoire
        g.code_insee,
        g.nom_commune,
        g.code_departement,
        g.nom_departement,

        -- Données démographiques et infrastructurelles
        g.population,
        g.surface_km2,
        IFNULL(s.nb_supports, 0) AS nb_supports,

        -- Densité de population
        ROUND(
            g.population / NULLIF(g.surface_km2, 0), 2
        ) AS densite_population,

        -- Habitants par site mobile
        ROUND(
            g.population / NULLIF(s.nb_supports, 0), 2
        ) AS habitants_par_site,

        -- KPI QoS globaux et effectifs associés
        m.debit_dl_median,
        IFNULL(m.nb_mesures_dl, 0) AS nb_mesures_dl,

        m.debit_ul_median,
        IFNULL(m.nb_mesures_ul, 0) AS nb_mesures_ul,

        m.rsrp_median,
        IFNULL(m.nb_mesures_rsrp, 0) AS nb_mesures_rsrp,

        m.rsrq_median,
        IFNULL(m.nb_mesures_rsrq, 0) AS nb_mesures_rsrq,

        -- Indicateurs radio spécifiques DOWNLOAD
        m.rsrp_dl_median,
        IFNULL(m.nb_mesures_rsrp_dl, 0) AS nb_mesures_rsrp_dl,

        m.rsrq_dl_median,
        IFNULL(m.nb_mesures_rsrq_dl, 0) AS nb_mesures_rsrq_dl,

        -- Indicateurs radio spécifiques UPLOAD
        m.rsrp_ul_median,
        IFNULL(m.nb_mesures_rsrp_ul, 0) AS nb_mesures_rsrp_ul,

        m.rsrq_ul_median,
        IFNULL(m.nb_mesures_rsrq_ul, 0) AS nb_mesures_rsrq_ul

    FROM geo_communes g

    -- Conservation des communes sans support physique
    LEFT JOIN supports_communes s
        ON g.code_insee = s.code_insee

    -- Conservation des communes sans mesure QoS
    LEFT JOIN medianes_communes m
        ON g.code_insee = m.code_insee
)

-- ----------------------------------------------------------------
-- Catégorisation des six KPI et qualification des effectifs
-- radio spécifiques selon les règles validées dans l'EDA
-- ----------------------------------------------------------------

SELECT
    -- Identification du territoire
    k.code_insee,
    k.nom_commune,
    k.code_departement,
    k.nom_departement,

    -- Données démographiques et infrastructurelles
    k.population,
    k.surface_km2,
    k.nb_supports,

    -- KPI de contexte
    k.densite_population,
    k.habitants_par_site,

    -- KPI QoS globaux et effectifs associés
    k.debit_dl_median,
    k.nb_mesures_dl,
    k.debit_ul_median,
    k.nb_mesures_ul,
    k.rsrp_median,
    k.nb_mesures_rsrp,
    k.rsrq_median,
    k.nb_mesures_rsrq,

    -- Indicateurs radio spécifiques DOWNLOAD
    k.rsrp_dl_median,
    k.nb_mesures_rsrp_dl,
    k.rsrq_dl_median,
    k.nb_mesures_rsrq_dl,

    -- Indicateurs radio spécifiques UPLOAD
    k.rsrp_ul_median,
    k.nb_mesures_rsrp_ul,
    k.rsrq_ul_median,
    k.nb_mesures_rsrq_ul,

    -- Catégorie de densité de population
    CASE
        WHEN densite_population IS NULL THEN 'Données indisponibles'
        WHEN densite_population < 50 THEN 'Faible'
        WHEN densite_population < 150 THEN 'Modéré'
        WHEN densite_population < 500 THEN 'Élevé'
        ELSE 'Très élevé'
    END AS categorie_densite_population,

    -- Catégorie du nombre d'habitants par site
    CASE
        WHEN habitants_par_site IS NULL THEN 'Données indisponibles'
        WHEN habitants_par_site < 500 THEN 'Faible'
        WHEN habitants_par_site < 1000 THEN 'Modéré'
        WHEN habitants_par_site < 1500 THEN 'Élevé'
        ELSE 'Très élevé'
    END AS categorie_habitants_par_site,

    -- Catégorie du débit DL
    CASE
        WHEN debit_dl_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_dl < 16 THEN 'Effectif insuffisant'
        WHEN debit_dl_median < 30 THEN 'Très faible'
        WHEN debit_dl_median < 100 THEN 'Faible'
        WHEN debit_dl_median < 200 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_debit_dl_median,

    -- Catégorie du débit UL
    CASE
        WHEN debit_ul_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_ul < 8 THEN 'Effectif insuffisant'
        WHEN debit_ul_median < 5 THEN 'Très faible'
        WHEN debit_ul_median < 15 THEN 'Faible'
        WHEN debit_ul_median < 30 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_debit_ul_median,

    -- Catégorie du RSRP global
    CASE
        WHEN rsrp_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrp < 100 THEN 'Effectif insuffisant'
        WHEN rsrp_median < -110 THEN 'Très faible'
        WHEN rsrp_median < -105 THEN 'Faible'
        WHEN rsrp_median < -100 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_rsrp_median,

    -- Catégorie du RSRQ global
    CASE
        WHEN rsrq_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrq < 100 THEN 'Effectif insuffisant'
        WHEN rsrq_median < -15 THEN 'Très faible'
        WHEN rsrq_median < -12 THEN 'Faible'
        WHEN rsrq_median < -10 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_rsrq_median,

    -- Statut d'effectif du RSRP spécifique DOWNLOAD
    CASE
        WHEN rsrp_dl_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrp_dl < 10 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrp_dl,

    -- Statut d'effectif du RSRQ spécifique DOWNLOAD
    CASE
        WHEN rsrq_dl_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrq_dl < 10 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrq_dl,

    -- Statut d'effectif du RSRP spécifique UPLOAD
    CASE
        WHEN rsrp_ul_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrp_ul < 5 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrp_ul,

    -- Statut d'effectif du RSRQ spécifique UPLOAD
    CASE
        WHEN rsrq_ul_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrq_ul < 5 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrq_ul

FROM kpi_communes k;
    
-- ----------------------------------------------------------------
-- 4.2. Vue consolidée des KPI au niveau départemental
-- Intégration des catégories et des indicateurs de contextualisation
-- radio spécifiques aux protocoles DOWNLOAD et UPLOAD.
-- ----------------------------------------------------------------

CREATE OR REPLACE SQL SECURITY INVOKER VIEW vue_kpi_departements AS

-- Agrégation de la population et des superficies départementales
WITH population_departements AS (

    SELECT
        code_departement,
        nom_departement,
        SUM(population) AS population,
        SUM(surface_km2) AS surface_km2

    FROM geo_communes
    GROUP BY code_departement, nom_departement
),

-- Agrégation des supports physiques distincts par département
supports_departements AS (

    SELECT
        g.code_departement,
        COUNT(DISTINCT a.id_support) AS nb_supports

    FROM anfr_site a

    -- Rattachement départemental via le référentiel communal
    INNER JOIN geo_communes g
        ON a.code_insee = g.code_insee

    GROUP BY g.code_departement
),

-- Sélection indépendante des mesures QoS valides
mesures_qos AS (

    -- Débits DL et UL : conservation des débits nuls
    SELECT
        code_insee,
        protocole AS indicateur,
        CASE
            WHEN protocole = 'DOWNLOAD' THEN debit_dl
            WHEN protocole = 'UPLOAD' THEN debit_ul
        END AS valeur

    FROM arcep_qos

    WHERE (protocole = 'DOWNLOAD' AND debit_dl IS NOT NULL)
       OR (protocole = 'UPLOAD' AND debit_ul IS NOT NULL)

    UNION ALL

    -- RSRP global : tous protocoles confondus
    SELECT
        code_insee,
        'RSRP' AS indicateur,
        rsrp AS valeur

    FROM arcep_qos
    WHERE rsrp IS NOT NULL

    UNION ALL

    -- RSRQ global : tous protocoles confondus
    SELECT
        code_insee,
        'RSRQ' AS indicateur,
        rsrq AS valeur

    FROM arcep_qos
    WHERE rsrq IS NOT NULL

    UNION ALL

    -- RSRP spécifique DL/UL : paires débit/RSRP valides
    SELECT
        code_insee,
        CASE
            WHEN protocole = 'DOWNLOAD' THEN 'RSRP_DL'
            WHEN protocole = 'UPLOAD' THEN 'RSRP_UL'
        END AS indicateur,
        rsrp AS valeur

    FROM arcep_qos

    WHERE rsrp IS NOT NULL
      AND (
          (protocole = 'DOWNLOAD' AND debit_dl IS NOT NULL)
          OR
          (protocole = 'UPLOAD' AND debit_ul IS NOT NULL)
      )

    UNION ALL

    -- RSRQ spécifique DL/UL : paires débit/RSRQ valides
    SELECT
        code_insee,
        CASE
            WHEN protocole = 'DOWNLOAD' THEN 'RSRQ_DL'
            WHEN protocole = 'UPLOAD' THEN 'RSRQ_UL'
        END AS indicateur,
        rsrq AS valeur

    FROM arcep_qos

    WHERE rsrq IS NOT NULL
      AND (
          (protocole = 'DOWNLOAD' AND debit_dl IS NOT NULL)
          OR
          (protocole = 'UPLOAD' AND debit_ul IS NOT NULL)
      )
),

-- Rattachement départemental de l'ensemble des mesures QoS
mesures_departements AS (

    SELECT
        g.code_departement,
        q.indicateur,
        q.valeur

    FROM mesures_qos q

    INNER JOIN geo_communes g
        ON q.code_insee = g.code_insee
),

-- Classement des mesures par département et indicateur
mesures_classees AS (

    SELECT
        code_departement,
        indicateur,
        valeur,

        -- Attribution d'un rang selon la valeur croissante
        ROW_NUMBER() OVER (
            PARTITION BY code_departement, indicateur
            ORDER BY valeur
        ) AS rang,

        -- Nombre total de mesures valides
        COUNT(*) OVER (
            PARTITION BY code_departement, indicateur
        ) AS nb_mesures

    FROM mesures_departements
),

-- Calcul des médianes et de leurs effectifs associés
medianes_departements AS (

    SELECT
        code_departement,

        -- Débit descendant médian
        ROUND(AVG(CASE
            WHEN indicateur = 'DOWNLOAD' THEN valeur
        END), 2) AS debit_dl_median,

        MAX(CASE
            WHEN indicateur = 'DOWNLOAD' THEN nb_mesures
        END) AS nb_mesures_dl,

        -- Débit montant médian
        ROUND(AVG(CASE
            WHEN indicateur = 'UPLOAD' THEN valeur
        END), 2) AS debit_ul_median,

        MAX(CASE
            WHEN indicateur = 'UPLOAD' THEN nb_mesures
        END) AS nb_mesures_ul,

        -- RSRP global médian
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRP' THEN valeur
        END), 2) AS rsrp_median,

        MAX(CASE
            WHEN indicateur = 'RSRP' THEN nb_mesures
        END) AS nb_mesures_rsrp,

        -- RSRQ global médian
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRQ' THEN valeur
        END), 2) AS rsrq_median,

        MAX(CASE
            WHEN indicateur = 'RSRQ' THEN nb_mesures
        END) AS nb_mesures_rsrq,

        -- RSRP spécifique DOWNLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRP_DL' THEN valeur
        END), 2) AS rsrp_dl_median,

        MAX(CASE
            WHEN indicateur = 'RSRP_DL' THEN nb_mesures
        END) AS nb_mesures_rsrp_dl,

        -- RSRQ spécifique DOWNLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRQ_DL' THEN valeur
        END), 2) AS rsrq_dl_median,

        MAX(CASE
            WHEN indicateur = 'RSRQ_DL' THEN nb_mesures
        END) AS nb_mesures_rsrq_dl,

        -- RSRP spécifique UPLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRP_UL' THEN valeur
        END), 2) AS rsrp_ul_median,

        MAX(CASE
            WHEN indicateur = 'RSRP_UL' THEN nb_mesures
        END) AS nb_mesures_rsrp_ul,

        -- RSRQ spécifique UPLOAD
        ROUND(AVG(CASE
            WHEN indicateur = 'RSRQ_UL' THEN valeur
        END), 2) AS rsrq_ul_median,

        MAX(CASE
            WHEN indicateur = 'RSRQ_UL' THEN nb_mesures
        END) AS nb_mesures_rsrq_ul

    FROM mesures_classees

    -- Sélection du ou des rangs centraux
    -- Effectif impair : une valeur centrale
    -- Effectif pair : deux valeurs centrales
    WHERE rang IN (
        (nb_mesures + 1) DIV 2,
        (nb_mesures + 2) DIV 2
    )

    GROUP BY code_departement
),

-- Consolidation des KPI et des indicateurs radio spécifiques
kpi_departements AS (

    SELECT
        -- Identification du territoire
        p.code_departement,
        p.nom_departement,

        -- Données démographiques et infrastructurelles
        p.population,
        p.surface_km2,
        IFNULL(s.nb_supports, 0) AS nb_supports,

        -- Densité de population
        ROUND(
            p.population / NULLIF(p.surface_km2, 0), 2
        ) AS densite_population,

        -- Habitants par site mobile
        ROUND(
            p.population / NULLIF(s.nb_supports, 0), 2
        ) AS habitants_par_site,

        -- KPI QoS globaux et effectifs associés
        m.debit_dl_median,
        IFNULL(m.nb_mesures_dl, 0) AS nb_mesures_dl,

        m.debit_ul_median,
        IFNULL(m.nb_mesures_ul, 0) AS nb_mesures_ul,

        m.rsrp_median,
        IFNULL(m.nb_mesures_rsrp, 0) AS nb_mesures_rsrp,

        m.rsrq_median,
        IFNULL(m.nb_mesures_rsrq, 0) AS nb_mesures_rsrq,

        -- Indicateurs radio spécifiques DOWNLOAD
        m.rsrp_dl_median,
        IFNULL(m.nb_mesures_rsrp_dl, 0) AS nb_mesures_rsrp_dl,

        m.rsrq_dl_median,
        IFNULL(m.nb_mesures_rsrq_dl, 0) AS nb_mesures_rsrq_dl,

        -- Indicateurs radio spécifiques UPLOAD
        m.rsrp_ul_median,
        IFNULL(m.nb_mesures_rsrp_ul, 0) AS nb_mesures_rsrp_ul,

        m.rsrq_ul_median,
        IFNULL(m.nb_mesures_rsrq_ul, 0) AS nb_mesures_rsrq_ul

    FROM population_departements p

    -- Conservation de tous les départements
    LEFT JOIN supports_departements s
        ON p.code_departement = s.code_departement

    LEFT JOIN medianes_departements m
        ON p.code_departement = m.code_departement
)

-- ----------------------------------------------------------------
-- Catégorisation des six KPI et qualification des effectifs
-- radio spécifiques selon les règles validées dans l'EDA
-- ----------------------------------------------------------------

SELECT
    -- Identification du territoire
    k.code_departement,
    k.nom_departement,

    -- Données démographiques et infrastructurelles
    k.population,
    k.surface_km2,
    k.nb_supports,

    -- KPI de contexte
    k.densite_population,
    k.habitants_par_site,

    -- KPI QoS globaux et effectifs associés
    k.debit_dl_median,
    k.nb_mesures_dl,
    k.debit_ul_median,
    k.nb_mesures_ul,
    k.rsrp_median,
    k.nb_mesures_rsrp,
    k.rsrq_median,
    k.nb_mesures_rsrq,

    -- Indicateurs radio spécifiques DOWNLOAD
    k.rsrp_dl_median,
    k.nb_mesures_rsrp_dl,
    k.rsrq_dl_median,
    k.nb_mesures_rsrq_dl,

    -- Indicateurs radio spécifiques UPLOAD
    k.rsrp_ul_median,
    k.nb_mesures_rsrp_ul,
    k.rsrq_ul_median,
    k.nb_mesures_rsrq_ul,

    -- Catégorie de densité de population
    CASE
        WHEN densite_population IS NULL THEN 'Données indisponibles'
        WHEN densite_population < 50 THEN 'Faible'
        WHEN densite_population < 150 THEN 'Modéré'
        WHEN densite_population < 500 THEN 'Élevé'
        ELSE 'Très élevé'
    END AS categorie_densite_population,

    -- Catégorie du nombre d'habitants par site
    CASE
        WHEN habitants_par_site IS NULL THEN 'Données indisponibles'
        WHEN habitants_par_site < 500 THEN 'Faible'
        WHEN habitants_par_site < 1000 THEN 'Modéré'
        WHEN habitants_par_site < 1500 THEN 'Élevé'
        ELSE 'Très élevé'
    END AS categorie_habitants_par_site,

    -- Catégorie du débit DL
    CASE
        WHEN debit_dl_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_dl < 50 THEN 'Effectif insuffisant'
        WHEN debit_dl_median < 30 THEN 'Très faible'
        WHEN debit_dl_median < 100 THEN 'Faible'
        WHEN debit_dl_median < 200 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_debit_dl_median,

    -- Catégorie du débit UL
    CASE
        WHEN debit_ul_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_ul < 30 THEN 'Effectif insuffisant'
        WHEN debit_ul_median < 5 THEN 'Très faible'
        WHEN debit_ul_median < 15 THEN 'Faible'
        WHEN debit_ul_median < 30 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_debit_ul_median,

    -- Catégorie du RSRP global
    CASE
        WHEN rsrp_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrp < 500 THEN 'Effectif insuffisant'
        WHEN rsrp_median < -110 THEN 'Très faible'
        WHEN rsrp_median < -105 THEN 'Faible'
        WHEN rsrp_median < -100 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_rsrp_median,

    -- Catégorie du RSRQ global
    CASE
        WHEN rsrq_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrq < 500 THEN 'Effectif insuffisant'
        WHEN rsrq_median < -15 THEN 'Très faible'
        WHEN rsrq_median < -12 THEN 'Faible'
        WHEN rsrq_median < -10 THEN 'Modéré'
        ELSE 'Élevé'
    END AS categorie_rsrq_median,

    -- Statut d'effectif du RSRP spécifique DOWNLOAD
    CASE
        WHEN rsrp_dl_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrp_dl < 50 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrp_dl,

    -- Statut d'effectif du RSRQ spécifique DOWNLOAD
    CASE
        WHEN rsrq_dl_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrq_dl < 50 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrq_dl,

    -- Statut d'effectif du RSRP spécifique UPLOAD
    CASE
        WHEN rsrp_ul_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrp_ul < 30 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrp_ul,

    -- Statut d'effectif du RSRQ spécifique UPLOAD
    CASE
        WHEN rsrq_ul_median IS NULL THEN 'Données indisponibles'
        WHEN nb_mesures_rsrq_ul < 30 THEN 'Effectif insuffisant'
        ELSE 'Effectif suffisant'
    END AS statut_rsrq_ul

FROM kpi_departements k;


-- ----------------------------------------------------------------
-- Contrôle préalable à la création de la vue des supports radiomobiles
-- Vérification de l'unicité géographique des supports physiques.
-- ----------------------------------------------------------------

SELECT
    id_support,
    COUNT(DISTINCT code_insee, latitude, longitude) AS nb_localisations

FROM anfr_site

GROUP BY id_support

HAVING nb_localisations <> 1
    OR SUM(
        code_insee IS NULL
        OR latitude IS NULL
        OR longitude IS NULL
    ) > 0;


-- ----------------------------------------------------------------
-- 4.3. Vue descriptive des supports radiomobiles
-- Localisation des supports physiques distincts pour la cartographie.
-- ----------------------------------------------------------------

CREATE OR REPLACE SQL SECURITY INVOKER VIEW vue_sites_radio AS

SELECT DISTINCT
    a.id_support,
    a.latitude,
    a.longitude,
    a.code_insee,
    g.code_departement

FROM anfr_site a

-- Rattachement départemental via le référentiel communal
INNER JOIN geo_communes g
    ON a.code_insee = g.code_insee;
    

-- Affichage des droits actuellement accordés à l'utilisateur du projet
SHOW GRANTS FOR 'reseaux_mobiles_user'@'localhost';

-- ----------------------------------------------------------------
-- Validation du volume et de l'unicité des supports radiomobiles
-- ----------------------------------------------------------------

SELECT
    -- Nombre total de lignes de la vue
    COUNT(*) AS nb_lignes,

    -- Nombre de supports physiques distincts
    COUNT(DISTINCT id_support) AS nb_supports_distincts

FROM vue_sites_radio;



-- ----------------------------------------------------------------
-- 5. Validation des résultats
-- Objectif : contrôler l'intégrité, la concordance des KPI et les performances des deux vues consolidées.
-- ----------------------------------------------------------------

-- ----------------------------------------------------------------
-- 5.1. Validation des volumes et de l'unicité territoriale
-- 5.2. Concordance des KPI et contrôle des performances
-- ----------------------------------------------------------------

-- Interrogation complète de la vue communale
-- Résultat attendu : 34 746 lignes et 17 colonnes
-- Export CSV pour les contrôles de cohérence
-- Relever le temps d'exécution dans Action Output
SELECT *
FROM vue_kpi_communes;
 

-- Interrogation complète de la vue départementale
-- Résultat attendu : 96 lignes et 15 colonnes
-- Export CSV pour les contrôles de cohérence
-- Relever le temps d'exécution dans Action Output
SELECT *
FROM vue_kpi_departements;


-- Interrogation de la vue communale avec un filtre départemental
-- Exemple : département des Bouches-du-Rhône
-- Simulation d'une future interrogation territoriale via FastAPI
-- Relever le temps d'exécution dans Action Output
SELECT *
FROM vue_kpi_communes
WHERE code_departement = '13';




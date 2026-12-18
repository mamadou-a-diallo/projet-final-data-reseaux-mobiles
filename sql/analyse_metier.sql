-- ============================================================
-- ANALYSE MÉTIER CROISÉE DES KPI TERRITORIAUX RADIOMOBILES
-- ============================================================

-- Objectif : identifier des territoires représentatifs pour orienter les investigations radiomobiles.
-- Réutilisation des catégories et des effectifs déjà calculés dans les vues SQL.
-- Aucune modification de la base de données et aucun recalcul des KPI.

USE reseaux_mobiles_db;

-- ------------------------------------------------------------
-- 1. Regroupement des données départementales et communales
-- ------------------------------------------------------------

-- UNION ALL regroupe les deux granularités territoriales sans supprimer de lignes.

WITH territoires AS (

    SELECT
        'Département' AS granularite,
        code_departement,
        nom_departement,
        NULL AS code_insee,
        NULL AS nom_commune,
        nb_supports,
        categorie_densite_population,
        categorie_habitants_par_site,
        categorie_debit_dl_median,
        categorie_debit_ul_median,
        categorie_rsrp_median,
        categorie_rsrq_median,
        nb_mesures_dl,
        nb_mesures_ul,
        nb_mesures_rsrp,
        nb_mesures_rsrq
    FROM vue_kpi_departements

    UNION ALL

    SELECT
        'Commune',
        code_departement,
        nom_departement,
        code_insee,
        nom_commune,
        nb_supports,
        categorie_densite_population,
        categorie_habitants_par_site,
        categorie_debit_dl_median,
        categorie_debit_ul_median,
        categorie_rsrp_median,
        categorie_rsrq_median,
        nb_mesures_dl,
        nb_mesures_ul,
        nb_mesures_rsrp,
        nb_mesures_rsrq
    FROM vue_kpi_communes
),


-- ------------------------------------------------------------
-- 2. Identification des profils métier
-- ------------------------------------------------------------

-- Les conditions sont évaluées dans l'ordre du CASE afin d'attribuer un seul profil à chaque territoire.

profils AS (

    SELECT
        granularite,
        code_departement,
        nom_departement,
        code_insee,
        nom_commune,
        nb_supports,
        categorie_densite_population,
        categorie_habitants_par_site,
        categorie_debit_dl_median,
        categorie_debit_ul_median,
        categorie_rsrp_median,
        categorie_rsrq_median,
        nb_mesures_dl,
        nb_mesures_ul,
        nb_mesures_rsrp,
        nb_mesures_rsrq,

        CASE

            -- Profil 1 : au moins un indicateur présente des données indisponibles ou des effectifs insuffisants.
            -- COALESCE permet également de prendre en compte les catégories NULL.
            WHEN COALESCE(categorie_densite_population, '') NOT IN ('Faible', 'Modéré', 'Élevé', 'Très élevé')
              OR COALESCE(categorie_habitants_par_site, '') NOT IN ('Faible', 'Modéré', 'Élevé', 'Très élevé')
              OR COALESCE(categorie_debit_dl_median, '') NOT IN ('Très faible', 'Faible', 'Modéré', 'Élevé')
              OR COALESCE(categorie_debit_ul_median, '') NOT IN ('Très faible', 'Faible', 'Modéré', 'Élevé')
              OR COALESCE(categorie_rsrp_median, '') NOT IN ('Très faible', 'Faible', 'Modéré', 'Élevé')
              OR COALESCE(categorie_rsrq_median, '') NOT IN ('Très faible', 'Faible', 'Modéré', 'Élevé')
                THEN 'Non concluant'

            -- Identification des profils présentant au moins un débit dégradé.
            WHEN categorie_debit_dl_median IN ('Très faible', 'Faible')
              OR categorie_debit_ul_median IN ('Très faible', 'Faible')

                THEN CASE

                    -- Profil 2 : débit faible associé à une puissance radio faible.
                    WHEN categorie_rsrp_median IN ('Très faible', 'Faible')
                        THEN 'Couverture potentiellement insuffisante'

                    -- Profil 3 : débit faible, puissance satisfaisante et qualité radio faible.
                    WHEN categorie_rsrq_median IN ('Très faible', 'Faible')
                        THEN 'Qualité radio dégradée'

                    -- Profil 4 : débit faible, radio satisfaisante et nombre élevé d'habitants par site.
                    WHEN categorie_habitants_par_site IN ('Élevé', 'Très élevé')
                        THEN 'Pression capacitaire potentielle'

                    -- Profil 6 : dégradation des débits sans correspondance avec les profils précédents.
                    ELSE 'Autres situations / signaux mixtes'

                END

            -- Profil 5 : débits, puissance et qualité radio satisfaisants.
            WHEN categorie_rsrp_median IN ('Modéré', 'Élevé')
             AND categorie_rsrq_median IN ('Modéré', 'Élevé')
                THEN 'Situation satisfaisante'

            -- Profil 6 : combinaisons restantes nécessitant une investigation complémentaire.
            ELSE 'Autres situations / signaux mixtes'

        END AS profil

    FROM territoires
),


-- ------------------------------------------------------------
-- 3. Classement des territoires par profil et catégorie de densité
-- ------------------------------------------------------------

classement AS (

    SELECT
        granularite,
        code_departement,
        nom_departement,
        code_insee,
        nom_commune,
        profil,
        nb_supports,
        categorie_densite_population,
        categorie_habitants_par_site,
        categorie_debit_dl_median,
        categorie_debit_ul_median,
        categorie_rsrp_median,
        categorie_rsrq_median,
        nb_mesures_dl,
        nb_mesures_ul,
        nb_mesures_rsrp,
        nb_mesures_rsrq,

        -- Comptage des territoires appartenant au même profil, à la même granularité et à la même catégorie de densité.
        COUNT(*) OVER (
            PARTITION BY granularite, profil, categorie_densite_population
        ) AS nb_territoires_profil,

        -- Classement décroissant des territoires selon l'effectif de mesure ARCEP le plus faible parmi les quatre KPI radiomobiles.
        -- LEAST identifie le plus petit des quatre effectifs de mesure sans les additionner.
        -- Ce classement constitue uniquement un critère de sélection

        ROW_NUMBER() OVER (
            PARTITION BY granularite, profil, categorie_densite_population
            ORDER BY LEAST(
                COALESCE(nb_mesures_dl, 0),
                COALESCE(nb_mesures_ul, 0),
                COALESCE(nb_mesures_rsrp, 0),
                COALESCE(nb_mesures_rsrq, 0)
            ) DESC,
            code_departement,
            code_insee
        ) AS rang

    FROM profils
)


-- ------------------------------------------------------------
-- 4. Extraction des territoires représentatifs
-- ------------------------------------------------------------

-- Conservation d'un territoire par profil, catégorie de densité et granularité.
-- Les valeurs numériques des KPI seront consultées dans Power BI.

SELECT
    granularite,
    code_departement,
    nom_departement,
    code_insee,
    nom_commune,
    profil,
    categorie_densite_population,
    categorie_habitants_par_site,
    categorie_debit_dl_median,
    categorie_debit_ul_median,
    categorie_rsrp_median,
    categorie_rsrq_median,
    nb_supports,
    nb_mesures_dl,
    nb_mesures_ul,
    nb_mesures_rsrp,
    nb_mesures_rsrq,
    nb_territoires_profil
FROM classement
WHERE rang = 1
ORDER BY granularite, profil, categorie_densite_population;
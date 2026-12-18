# Gestion de la cartographie communale pour Azure Maps

import json
from pathlib import Path

import geopandas as gpd


# 1. Configuration du chemin d'accès au GeoParquet

racine_projet = Path(__file__).resolve().parents[1]

chemin_geo_contours = (
    racine_projet / "data" / "processed" / "geo_contours_clean.parquet"
)


# 2. Configuration des palettes de couleurs

# KPI de contexte
couleurs_contexte = {
    "Faible": "#16A34A",
    "Modéré": "#3B82F6",
    "Élevé": "#F97316",
    "Très élevé": "#DC2626",
    "Données indisponibles": "#9CA3AF"
}

# KPI QoS et radio
couleurs_qos = {
    "Très faible": "#DC2626",
    "Faible": "#F97316",
    "Modéré": "#3B82F6",
    "Élevé": "#16A34A",
    "Données indisponibles": "#9CA3AF",
    "Effectif insuffisant": "#6B7280"
}

# Association des six KPI aux palettes correspondantes
palettes_kpi = {
    "densite_population": couleurs_contexte,
    "habitants_par_site": couleurs_contexte,
    "debit_dl_median": couleurs_qos,
    "debit_ul_median": couleurs_qos,
    "rsrp_median": couleurs_qos,
    "rsrq_median": couleurs_qos
}


# 3. Chargement et indexation des géométries communales

def charger_geometries():
    """Charge et indexe les géométries communales par département."""

    # Lecture unique du GeoParquet validé par le pipeline ETL
    gdf = gpd.read_parquet(chemin_geo_contours)

    # Ajout du code départemental en mémoire uniquement
    gdf["code_departement"] = gdf["code_insee"].str[:2]

    # Regroupement des géométries par département
    return {
        code: groupe.reset_index(drop=True)
        for code, groupe in gdf.groupby("code_departement")
    }


# 4. Génération du GeoJSON communal coloré

def generer_geojson(
    geometries_par_departement,
    df_kpi_communes,
    code_departement,
    kpi
):
    """Génère en mémoire le GeoJSON du département et du KPI sélectionnés."""

    # Sélection des géométries et de la palette
    gdf_departement = geometries_par_departement[code_departement]
    couleurs = palettes_kpi[kpi]
    colonne_categorie = f"categorie_{kpi}"

    # Récupération des catégories KPI depuis le cache tabulaire
    categories = (
        df_kpi_communes.loc[
            df_kpi_communes["code_departement"] == code_departement
        ]
        .set_index("code_insee")[colonne_categorie]
        .to_dict()
    )

    # Conversion des géométries communales en objets GeoJSON
    features = list(gdf_departement.iterfeatures(drop_id=True))

    # Attribution des couleurs selon les catégories SQL
    for feature in features:

        code_insee = feature["properties"]["code_insee"]
        categorie = categories[code_insee]

        feature["properties"].update({
            colonne_categorie: categorie,
            "fillColor": couleurs[categorie],
            "fillOpacity": 0.6,
            "strokeColor": "#D1D5DB",
            "strokeWidth": 1
        })

    # Génération du GeoJSON compact en mémoire
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": features
        },
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False
    )


# 5. Vérification de la compatibilité des deux caches

def verifier_cache_cartographique(
    geometries_par_departement,
    communes
):
    """Vérifie la correspondance entre les géométries et les KPI."""

    # Construction du référentiel communal depuis le cache SQL existant
    codes_cache = {}

    for ligne in communes:

        code_departement = ligne["code_departement"]
        code_insee = ligne["code_insee"]

        codes_cache.setdefault(code_departement, set()).add(code_insee)

        # Vérification de la compatibilité des catégories SQL avec les palettes utilisées pour les six KPI
        for kpi, couleurs in palettes_kpi.items():

            categorie = ligne.get(f"categorie_{kpi}")

            if categorie not in couleurs:
                raise ValueError(
                    f"Catégorie non reconnue : {kpi}, "
                    f"{code_insee}, {categorie}"
                )

    # Construction du référentiel issu du cache géographique
    codes_geo = {
        code: set(groupe["code_insee"])
        for code, groupe in geometries_par_departement.items()
    }

    # Vérification de la correspondance entre les deux sources
    # afin de détecter notamment un éventuel décalage de millésime
    if codes_cache != codes_geo:
        raise ValueError(
            "Correspondance entre les géométries et les KPI non conforme."
        )
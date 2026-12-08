# Préparation des données géographiques et démographiques communales

import logging
import os
import sys
import numpy as np
from pathlib import Path

# Configuration GDAL pour l'environnement Anaconda sous Windows
chemin_gdal = Path(sys.prefix) / "Library" / "share" / "gdal"

if chemin_gdal.is_dir():
    os.environ.setdefault("GDAL_DATA", str(chemin_gdal))

import geopandas as gpd


# 1. Configuration du journal et du chemin d'accès

journal = logging.getLogger(__name__)

racine_projet = Path(__file__).resolve().parents[1]
chemin_geo_raw = racine_projet / "data" / "raw" / "communes_geo_population.geojson"

departements_metropolitains = {
    str(i).zfill(2) for i in range(1, 96) if i != 20
} | {"2A", "2B"}

regions_metropolitaines = {
    "11", "24", "27", "28", "32", "44", "52",
    "53", "75", "76", "84", "93", "94"
}

types_attendus = {
    "code_insee": "string",
    "nom_commune": "string",
    "code_departement": "string",
    "nom_departement": "category",
    "code_region": "string",
    "nom_region": "category",
    "population": "int64",
    "surface_km2": "float64",
    "geometry": "geometry"
}

formats_geographiques = {
    "code_insee": r"(?:[0-9]{2}|2[AB])[0-9]{3}",
    "code_departement": r"(?:[0-9]{2}|2[AB])",
    "code_region": r"[0-9]{2}"
}


# 2. Chargement des données brutes

def charger(chemin_geo):
    """Charge les données géographiques et démographiques communales."""

    gdf_contours_geo = gpd.read_file(chemin_geo)

    journal.info("Geo - Dimensions initiales : %s", gdf_contours_geo.shape)

    return gdf_contours_geo


# 3. Fonction de validation des contrôles qualité

def controler(controles):
    """Journalise les contrôles et interrompt le traitement en cas d'échec."""

    for nom, resultat in controles.items():
        if resultat:
            journal.info("Contrôle OK : %s", nom)
        else:
            journal.error("Contrôle ÉCHOUÉ : %s", nom)

    if not all(controles.values()):
        raise ValueError("Geo : un ou plusieurs contrôles qualité ont échoué.")


# a. Diagnostic initial et b. Analyse de la granularité

def diagnostiquer(gdf_contours_geo):
    """Vérifie la granularité et les principales règles métiers."""

    journal.info("Geo - Valeurs manquantes :\n%s", gdf_contours_geo.isna().sum())
    journal.info("Geo - CRS initial : %s", gdf_contours_geo.crs)

    # Identification des codes et noms contenus dans les dictionnaires
    codes_departements = gdf_contours_geo["departement"].str.get("code")
    noms_departements = gdf_contours_geo["departement"].str.get("nom")

    codes_regions = gdf_contours_geo["region"].str.get("code")
    noms_regions = gdf_contours_geo["region"].str.get("nom")

    population = gdf_contours_geo["population"]

    controles = {
        "Clé métier initiale unique et complète":
            gdf_contours_geo["code"].is_unique
            and gdf_contours_geo["code"].notna().all(),

        "Colonnes utiles complètes":
            not gdf_contours_geo.drop(columns="codeEpci").isna().any().any(),

        "Format des codes géographiques":
            gdf_contours_geo["code"].str.fullmatch(
                formats_geographiques["code_insee"], na=False
            ).all()
            and gdf_contours_geo["codeDepartement"].str.fullmatch(
                formats_geographiques["code_departement"], na=False
            ).all()
            and gdf_contours_geo["codeRegion"].str.fullmatch(
                formats_geographiques["code_region"], na=False
            ).all(),

        "Cohérence commune / département":
            (gdf_contours_geo["code"].str[:2] ==
             gdf_contours_geo["codeDepartement"]).fillna(False).all(),

        "Un seul rattachement régional par département":
            (gdf_contours_geo.groupby("codeDepartement")["codeRegion"].nunique() == 1).all(),

        "Périmètre métropolitain":
            set(gdf_contours_geo["codeDepartement"]) == departements_metropolitains
            and set(gdf_contours_geo["codeRegion"]) == regions_metropolitaines,

        "Concordance des codes administratifs redondants":
            gdf_contours_geo["codeDepartement"].eq(codes_departements).fillna(False).all()
            and gdf_contours_geo["codeRegion"].eq(codes_regions).fillna(False).all(),

        "Noms administratifs renseignés":
            noms_departements.notna().all()
            and noms_regions.notna().all(),

        "Population entière, positive ou nulle":
            population.notna().all()
            and np.isfinite(population).all()
            and (population >= 0).all()
            and (population % 1 == 0).all()
    }

    controler(controles)

    journal.info("Geo - Nombre de départements : %s", len(departements_metropolitains))
    journal.info("Geo - Nombre de régions : %s", len(regions_metropolitaines))
    journal.info("Geo - Communes sans habitants : %s", (population == 0).sum())


# c. Nettoyage des données

def nettoyer(gdf_contours_geo):
    """Supprime les attributs inutiles et redondants."""

    colonnes_a_supprimer = [
        "codeDepartement", "codeRegion", "codeEpci"
    ]

    gdf_contours_geo_clean = gdf_contours_geo.drop(columns=colonnes_a_supprimer)

    journal.info("Geo - Dimensions après nettoyage : %s", gdf_contours_geo_clean.shape)
    journal.info("Geo - Colonnes supprimées : %s", len(colonnes_a_supprimer))

    return gdf_contours_geo_clean


# d. Homogénéisation des données

def homogeneiser(gdf_contours_geo_clean):
    """Standardise les attributs administratifs, les types, les formats et les unités."""

    # Extraction des attributs administratifs
    for attribut in ["departement", "region"]:
        gdf_contours_geo_clean[f"code_{attribut}"] = (
            gdf_contours_geo_clean[attribut].str.get("code")
        )
        gdf_contours_geo_clean[f"nom_{attribut}"] = (
            gdf_contours_geo_clean[attribut].str.get("nom")
        )

    # Suppression des dictionnaires devenus inutiles
    gdf_contours_geo_clean = gdf_contours_geo_clean.drop(
        columns=["departement", "region"]
    )

    # Renommage des colonnes
    mapping_colonnes_geo = {
        "code": "code_insee",
        "nom": "nom_commune",
        "surface": "surface_km2"
    }

    gdf_contours_geo_clean = gdf_contours_geo_clean.rename(columns=mapping_colonnes_geo)

    # Standardisation des types hors géométrie
    gdf_contours_geo_clean = gdf_contours_geo_clean.astype({
        col: dtype for col, dtype in types_attendus.items()
        if col != "geometry"
    })

    # Harmonisation des formats des codes géographiques
    longueurs_codes = {
        "code_insee": 5,
        "code_departement": 2,
        "code_region": 2
    }

    for col, longueur in longueurs_codes.items():
        gdf_contours_geo_clean[col] = (
            gdf_contours_geo_clean[col].str.zfill(longueur)
        )

    # Conversion des superficies des hectares en km²
    gdf_contours_geo_clean["surface_km2"] = (
        gdf_contours_geo_clean["surface_km2"] / 100
    )

    # Réorganisation des colonnes selon la structure cible
    gdf_contours_geo_clean = gdf_contours_geo_clean[list(types_attendus)]

    journal.info("Geo - Dimensions après homogénéisation : %s", gdf_contours_geo_clean.shape)

    return gdf_contours_geo_clean


# Contrôle de conservation des données sources

def controler_conservation(gdf_contours_geo, gdf_contours_geo_clean):
    """Vérifie la conservation exacte des données administratives, démographiques et géographiques."""

    # Alignement des datasets par code INSEE
    geo_source = gdf_contours_geo.set_index("code").sort_index()
    geo_homogeneise = gdf_contours_geo_clean.set_index("code_insee").sort_index()

    # Harmonisation du type des index pour la comparaison
    geo_source.index = geo_source.index.astype("string")

    attributs_reference = {
        "nom_commune": geo_source["nom"],
        "code_departement": geo_source["departement"].str.get("code"),
        "nom_departement": geo_source["departement"].str.get("nom"),
        "code_region": geo_source["region"].str.get("code"),
        "nom_region": geo_source["region"].str.get("nom")
    }

    controles = {
        "Conservation des codes INSEE":
            geo_source.index.equals(geo_homogeneise.index),

        "Conservation des attributs administratifs":
            all(
                geo_homogeneise[col].astype("string").equals(reference.astype("string"))
                for col, reference in attributs_reference.items()
            ),

        "Conservation des populations":
            geo_homogeneise["population"].equals(
                geo_source["population"].astype("int64")
            ),

        "Conformité des superficies individuelles":
            geo_homogeneise["surface_km2"].equals(
                geo_source["surface"].astype("float64") / 100
            ),

        "Conservation exacte des géométries":
            geo_homogeneise.geometry.geom_equals_exact(
                geo_source.geometry, tolerance=0
            ).all(),

        "Conservation du CRS":
            gdf_contours_geo_clean.crs == gdf_contours_geo.crs
    }

    controler(controles)


# e. Recherche des doublons géométriques

def compter_doublons_geometriques(gdf_contours_geo_clean):
    """Recherche les couples de géométries topologiquement équivalentes."""

    geometries = gdf_contours_geo_clean.geometry.reset_index(drop=True)

    # Deux géométries équivalentes possèdent nécessairement les mêmes bornes
    bornes = geometries.bounds

    candidats = bornes[bornes.duplicated(keep=False)]

    nombre_doublons = 0

    # Comparaison uniquement des géométries ayant les mêmes bornes
    for _, groupe in candidats.groupby(list(bornes.columns), sort=False):

        for i in groupe.index:
            for j in groupe.index:

                # Éviter les autocomparaisons et les comparaisons répétées
                if j > i:
                    if geometries.iloc[i].equals(geometries.iloc[j]):
                        nombre_doublons += 1

    journal.info("Geo - Couples de géométries équivalentes : %s", nombre_doublons)

    return nombre_doublons


# f. Contrôle qualité final

def controler_geo(gdf_contours_geo_clean, nb_lignes_attendu):
    """Vérifie les cinq critères de qualité définis dans le notebook."""

    # Contrôle des types et formats
    controle_types = (
        gdf_contours_geo_clean.dtypes.astype(str).to_dict() == types_attendus
    )

    controle_formats = all(
        gdf_contours_geo_clean[col].str.fullmatch(format_attendu, na=False).all()
        for col, format_attendu in formats_geographiques.items()
    )

    # Contrôle de la validité démographique et surfacique
    controle_population = (
        gdf_contours_geo_clean["population"].notna().all()
        and (gdf_contours_geo_clean["population"] >= 0).all()
    )

    controle_surface = (
        np.isfinite(gdf_contours_geo_clean["surface_km2"]).all()
        and (gdf_contours_geo_clean["surface_km2"] > 0).all()
    )

    # Contrôle des géométries et du CRS
    geometries = gdf_contours_geo_clean.geometry

    controle_geometries = (
        geometries.notna().all()
        and not geometries.is_empty.any()
        and geometries.is_valid.all()
        and geometries.geom_type.isin(["Polygon", "MultiPolygon"]).all()
    )

    controle_crs = (
        gdf_contours_geo_clean.crs is not None
        and gdf_contours_geo_clean.crs.to_epsg() == 4326
    )

    # Recherche des doublons géométriques uniquement si les géométries sont valides
    controle_doublons_geo = (
        controle_geometries
        and compter_doublons_geometriques(gdf_contours_geo_clean) == 0
    )

    # Les cinq contrôles qualité finaux
    controles_qualite = {
        "Dimensions et structure finales":
            nb_lignes_attendu > 0
            and gdf_contours_geo_clean.shape == (nb_lignes_attendu, len(types_attendus))
            and list(gdf_contours_geo_clean.columns) == list(types_attendus),

        "Types et formats":
            controle_types and controle_formats,

        "Unicité et complétude de la clé métier et des attributs":
            gdf_contours_geo_clean["code_insee"].is_unique
            and not gdf_contours_geo_clean.isna().any().any(),

        "Validité démographique et surfacique":
            controle_population and controle_surface,

        "Qualité et unicité des géométries et conformité du CRS":
            controle_geometries and controle_doublons_geo and controle_crs
    }

    controler(controles_qualite)

    journal.info("Geo - Population totale : %s", gdf_contours_geo_clean["population"].sum())
    journal.info("Geo - Superficie totale : %.4f km²", gdf_contours_geo_clean["surface_km2"].sum())
    journal.info("Geo - Répartition des géométries :\n%s", geometries.geom_type.value_counts())

    journal.info(
        "Geo - Contrôle qualité final : %s/%s",
        sum(controles_qualite.values()), len(controles_qualite)
    )


# 4. Fonction principale de préparation Geo

def preparer_geo(chemin_geo=chemin_geo_raw):
    """Orchestre la préparation et retourne le GeoDataFrame validé."""

    journal.info("Début de la préparation Geo.")

    try:
        gdf_contours_geo = charger(chemin_geo)
        diagnostiquer(gdf_contours_geo)

        # Calcul dynamique du volume attendu
        nb_lignes_attendu = len(gdf_contours_geo)

        gdf_contours_geo_clean = nettoyer(gdf_contours_geo)
        gdf_contours_geo_clean = homogeneiser(gdf_contours_geo_clean)

        controler_geo(gdf_contours_geo_clean, nb_lignes_attendu)
        controler_conservation(gdf_contours_geo, gdf_contours_geo_clean)

        journal.info(
            "Préparation Geo terminée. Dimensions : %s",
            gdf_contours_geo_clean.shape
        )

        return gdf_contours_geo_clean

    except Exception:
        journal.exception("Échec de la préparation Geo.")
        raise


# 5. Exécution autonome du script

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%d/%m/%Y %H:%M:%S",
        force=True
    )

    gdf_contours_geo_clean = preparer_geo()
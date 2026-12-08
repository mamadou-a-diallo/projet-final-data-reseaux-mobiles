# Harmonisation intersources des données ANFR, ARCEP QoS et API Géo

import logging
import pandas as pd
import geopandas as gpd
import numpy as np
from pathlib import Path


# 1. Configuration du journal et des paramètres

journal = logging.getLogger(__name__)

racine_projet = Path(__file__).resolve().parents[1]
chemin_reference_geo = racine_projet / "data/reference/correspondances_communes_api_geo.json"
dossier_processed = racine_projet / "data/processed"

crs_cible = "EPSG:4326"
crs_metrique = "EPSG:2154"

colonnes_geographiques = ["code_insee", "code_departement"]
colonnes_spatiales = ["code_insee", "latitude", "longitude"]

formats_geographiques = {
    "code_insee": r"(?:[0-9]{2}|2[AB])[0-9]{3}",
    "code_departement": r"(?:[0-9]{2}|2[AB])"
}

cles_metiers = {
    "ANFR": ["id_support", "id_station_anfr", "techno_frequence"],
    "ARCEP QoS": [
        "operateur", "protocole", "date_mesure",
        "heure_mesure", "latitude", "longitude"
    ],
    "API Geo": ["code_insee"]
}

# Correspondances des arrondissements municipaux

mapping_arrondissements = {
    **{str(code): "75056" for code in range(75101, 75121)},
    **{str(code): "69123" for code in range(69381, 69390)},
    **{str(code): "13055" for code in range(13201, 13217)}
}

codes_arrondissements = set(mapping_arrondissements)

# Catégories de cohérence spatiale

categories_spatiales = [
    "Concordant",
    "Micro-écart",
    "Écart intermédiaire",
    "Écart majeur",
    "Aucune commune identifiée"
]

colonne_statut = "statut_coherence_spatiale"

type_statut_spatial = pd.CategoricalDtype(
    categories=categories_spatiales, ordered=False
)


# 2. Fonction commune de validation des contrôles qualité

def controler(controles):
    """Journalise les contrôles et interrompt le traitement en cas d'échec."""

    for nom, resultat in controles.items():
        if resultat:
            journal.info("Contrôle OK : %s", nom)
        else:
            journal.error("Contrôle ÉCHOUÉ : %s", nom)

    if not all(controles.values()):
        raise ValueError("Harmonisation : un ou plusieurs contrôles ont échoué.")


# b. Diagnostic de compatibilité intersources

def diagnostiquer(datasets):
    """Vérifie la compatibilité des trois datasets préparés."""

    departements_geo = set(datasets["API Geo"]["code_departement"])
    codes_insee_geo = set(datasets["API Geo"]["code_insee"])

    controles = {}

    for nom, dataset in datasets.items():

        journal.info("%s - Dimensions initiales : %s", nom, dataset.shape)

        controles[f"{nom} - Formats géographiques"] = all(
            dataset[col].str.fullmatch(format_attendu, na=False).all()
            for col, format_attendu in formats_geographiques.items()
        )

        if nom != "API Geo":
            controles[f"{nom} - Couverture départementale"] = (
                set(dataset["code_departement"]) == departements_geo
            )

    controles["Concordance des opérateurs"] = (
        set(datasets["ANFR"]["operateur"].dropna())
        == set(datasets["ARCEP QoS"]["operateur"].dropna())
    )

    controles["Conformité du CRS"] = (
        datasets["API Geo"].crs is not None
        and datasets["API Geo"].crs.to_epsg() == 4326
    )

    controler(controles)

    return codes_insee_geo, departements_geo


# c. Analyse des correspondances géographiques

def analyser_correspondances(datasets_a_analyser, codes_insee_geo):
    """Identifie les codes INSEE non appariés hors arrondissements."""

    codes_a_analyser = set()

    for nom, dataset in datasets_a_analyser.items():

        non_apparies = dataset.loc[
            ~dataset["code_insee"].isin(codes_insee_geo), "code_insee"
        ]

        codes_a_analyser.update(set(non_apparies) - codes_arrondissements)

        journal.info("%s - Codes non appariés : %s", nom, non_apparies.nunique())
        journal.info("%s - Lignes non appariées : %s", nom, len(non_apparies))
        journal.info("%s - Lignes associées aux arrondissements : %s",
                     nom, non_apparies.isin(codes_arrondissements).sum())

    journal.info("Anciens codes INSEE à analyser : %s", len(codes_a_analyser))

    return codes_a_analyser


# c-bis.1. Chargement et validation du référentiel complémentaire

def charger_reference_geo(chemin_reference, codes_insee_geo, departements_geo):
    """Charge et valide le référentiel complémentaire API Géo."""

    df_reference_geo = pd.read_json(
        chemin_reference,
        dtype={"code": "string", "nom": "string", "codeDepartement": "string"}
    )

    journal.info("Référentiel auxiliaire - Dimensions : %s", df_reference_geo.shape)

    if not {"code", "nom", "codeDepartement"}.issubset(df_reference_geo.columns):
        raise ValueError("Colonnes obligatoires absentes du référentiel.")

    champs_disponibles = [
        col for col in ["anciensCodes", "deleguees", "associees"]
        if col in df_reference_geo.columns
    ]

    controles = {
        "Absence de doublons exacts":
            not df_reference_geo.astype("string").duplicated().any(),

        "Unicité et complétude de la clé métier":
            df_reference_geo["code"].is_unique
            and df_reference_geo["code"].notna().all(),

        "Formats des codes INSEE":
            df_reference_geo["code"].str.fullmatch(
                formats_geographiques["code_insee"], na=False
            ).all(),

        "Périmètre métropolitain":
            df_reference_geo["codeDepartement"].notna().all()
            and set(df_reference_geo["codeDepartement"]) == departements_geo,

        "Complétude des noms":
            df_reference_geo["nom"].notna().all(),

        "Couverture du référentiel communal":
            set(df_reference_geo["code"]) == codes_insee_geo,

        "Disponibilité des attributs complémentaires":
            bool(champs_disponibles)
    }

    controler(controles)

    journal.info("Référentiel auxiliaire - Contrôles validés : %s/%s",
                 sum(controles.values()), len(controles))

    return df_reference_geo, champs_disponibles


# c-bis.2. Construction du mapping des anciens codes INSEE

def construire_mapping_communes(df_reference_geo, champs_disponibles,
                                codes_a_analyser, codes_insee_geo):
    """Identifie les correspondances administratives uniques et valides."""

    correspondances = []

    for _, commune in df_reference_geo.iterrows():

        for champ in champs_disponibles:

            valeurs = commune[champ]

            if not isinstance(valeurs, list):
                continue

            for valeur in valeurs:

                if isinstance(valeur, dict):
                    code_source = valeur.get("code")
                elif isinstance(valeur, str):
                    code_source = valeur
                else:
                    continue

                if code_source in codes_a_analyser:
                    correspondances.append({
                        "code_insee_source": code_source,
                        "code_insee_cible": commune["code"]
                    })

    df_correspondances_geo = pd.DataFrame(
        correspondances,
        columns=["code_insee_source", "code_insee_cible"]
    ).drop_duplicates()

    # Identification des codes présentant plusieurs rattachements

    nombre_cibles = (
        df_correspondances_geo.groupby("code_insee_source")["code_insee_cible"]
        .nunique()
    )

    codes_ambigus = set(nombre_cibles[nombre_cibles > 1].index)

    mapping_communes = (
        df_correspondances_geo.loc[
            ~df_correspondances_geo["code_insee_source"].isin(codes_ambigus)
            & df_correspondances_geo["code_insee_cible"].isin(codes_insee_geo)
        ]
        .set_index("code_insee_source")["code_insee_cible"]
        .to_dict()
    )

    journal.info("Anciens codes INSEE résolus : %s", len(mapping_communes))
    journal.info("Codes ambigus : %s", sorted(codes_ambigus))
    journal.info("Codes non résolus : %s", sorted(codes_a_analyser - set(mapping_communes)))

    controler({
        "Dictionnaire de correspondance complet et valide":
            set(mapping_communes) == codes_a_analyser
            and set(mapping_communes.values()).issubset(codes_insee_geo)
    })

    return mapping_communes


# d. Harmonisation administrative

def harmoniser_codes(datasets_a_analyser, gdf_contours_geo_harmonise,
                     codes_insee_geo, mapping_communes):
    """Harmonise les types géographiques, les arrondissements et les anciens codes."""

    df_anfr = datasets_a_analyser["ANFR"]

    # d.1. Standardisation des types et rattachement des arrondissements ANFR

    df_anfr[colonnes_geographiques] = df_anfr[colonnes_geographiques].astype("string")

    controler({
        "Présence des communes cibles des arrondissements":
            set(mapping_arrondissements.values()).issubset(codes_insee_geo)
    })

    journal.info("ANFR - Lignes associées aux arrondissements harmonisées : %s",
                 df_anfr["code_insee"].isin(mapping_arrondissements).sum())

    df_anfr["code_insee"] = df_anfr["code_insee"].replace(mapping_arrondissements)

    # d.2. Harmonisation des anciens codes INSEE

    mapping_commune_departement = (
        gdf_contours_geo_harmonise.set_index("code_insee")["code_departement"].to_dict()
    )

    for nom, dataset in datasets_a_analyser.items():

        journal.info("%s - Lignes associées aux anciens codes harmonisées : %s",
                     nom, dataset["code_insee"].isin(mapping_communes).sum())

        dataset["code_insee"] = dataset["code_insee"].replace(mapping_communes)

        controler({
            f"{nom} - Correspondance des codes INSEE":
                dataset["code_insee"].isin(codes_insee_geo).all(),

            f"{nom} - Cohérence commune / département":
                dataset["code_departement"].eq(
                    dataset["code_insee"].map(mapping_commune_departement)
                ).fillna(False).all()
        })

        journal.info("%s - Codes INSEE distincts : %s", nom, dataset["code_insee"].nunique())


# e.1. Contrôle de la cohérence spatiale

def controler_coherence_spatiale(datasets_a_analyser, contours_reference):
    """Vérifie l'appartenance des points aux communes déclarées."""

    incoherences_spatiales = {}

    for nom, dataset in datasets_a_analyser.items():

        # Contrôle des localisations distinctes uniquement

        df_points_uniques = (
            dataset[colonnes_spatiales].drop_duplicates().reset_index(drop=True)
        )

        points = gpd.GeoSeries(
            gpd.points_from_xy(
                df_points_uniques["longitude"], df_points_uniques["latitude"]
            ),
            crs=crs_cible
        )

        contours_associes = gpd.GeoSeries(
            df_points_uniques["code_insee"].map(contours_reference),
            crs=crs_cible
        )

        df_points_uniques["concordance_spatiale"] = points.covered_by(contours_associes)

        masque_concordants = (
            dataset[colonnes_spatiales]
            .merge(df_points_uniques, on=colonnes_spatiales,
                   how="left", validate="many_to_one")["concordance_spatiale"]
            .to_numpy()
        )

        incoherences_spatiales[nom] = dataset.loc[~masque_concordants].copy()

        journal.info("%s - Lignes concordantes : %s", nom, masque_concordants.sum())
        journal.info("%s - Lignes non concordantes : %s", nom, (~masque_concordants).sum())
        journal.info("%s - Taux de concordance spatiale : %.4f %%",
                     nom, masque_concordants.mean() * 100)

    return incoherences_spatiales


# e.2. Analyse et e.3. Qualification des écarts spatiaux

def qualifier_ecarts_spatiaux(incoherences_spatiales, datasets_origine,
                              contours_reference, gdf_contours_geo_harmonise):
    """Calcule les distances et qualifie les écarts spatiaux."""

    contours_communes = (
        gdf_contours_geo_harmonise[["code_insee", "geometry"]]
        .rename(columns={"code_insee": "code_insee_spatial"})
    )

    qualifications_ecarts_spatiaux = {}

    for nom, ecarts in incoherences_spatiales.items():

        if ecarts.empty:
            journal.info("%s - Aucun écart spatial.", nom)
            continue

        # Regroupement des localisations distinctes non concordantes

        df_localisations = ecarts[colonnes_spatiales].drop_duplicates().reset_index(drop=True)

        journal.info("%s - Localisations distinctes non concordantes : %s",
                     nom, len(df_localisations))

        journal.info("%s - Lignes non concordantes ayant été harmonisées : %s",
                     nom, (ecarts["code_insee"] !=
                           datasets_origine[nom].loc[ecarts.index, "code_insee"]).sum())

        gdf_ecarts = gpd.GeoDataFrame(
            df_localisations,
            geometry=gpd.points_from_xy(
                df_localisations["longitude"], df_localisations["latitude"]
            ),
            crs=crs_cible
        )

        # Reprojection temporaire Lambert-93 pour calculer les distances en mètres

        points_metriques = gdf_ecarts.geometry.to_crs(crs_metrique)

        contours_metriques = (
            contours_reference.loc[gdf_ecarts["code_insee"].unique()]
            .to_crs(crs_metrique)
        )

        contours_associes_metriques = gpd.GeoSeries(
            gdf_ecarts["code_insee"].map(contours_metriques),
            index=gdf_ecarts.index, crs=crs_metrique
        )

        gdf_ecarts["distance_contour_m"] = (
            points_metriques.distance(contours_associes_metriques)
        )

        # Identification des communes contenant les points non concordants

        jointure_spatiale = gpd.sjoin(
            gdf_ecarts, contours_communes, how="left", predicate="intersects"
        )

        communes_spatiales = (
            jointure_spatiale.groupby(level=0)["code_insee_spatial"]
            .agg(lambda codes: tuple(sorted(codes.dropna().unique())))
        )

        gdf_ecarts["codes_insee_spatiaux"] = communes_spatiales

        gdf_ecarts["nb_communes_spatiales"] = (
            gdf_ecarts["codes_insee_spatiaux"].apply(len)
        )

        # Qualification des écarts selon les seuils validés

        gdf_ecarts["categorie_ecart"] = np.select(
            [
                gdf_ecarts["nb_communes_spatiales"] == 0,
                gdf_ecarts["distance_contour_m"] > 5000,
                gdf_ecarts["distance_contour_m"] > 100
            ],
            [
                "Aucune commune identifiée",
                "Écart majeur",
                "Écart intermédiaire"
            ],
            default="Micro-écart"
        )

        qualifications_ecarts_spatiaux[nom] = gdf_ecarts[
            colonnes_spatiales + ["categorie_ecart"]
        ]

    return qualifications_ecarts_spatiaux


# e.4. Construction des statuts de cohérence spatiale

def construire_statuts(dataset, ecarts, qualifications):
    """Attribue les statuts sans modifier les coordonnées ni les codes INSEE."""

    statuts = pd.Series("Concordant", index=dataset.index, dtype="string")

    if not ecarts.empty:

        categories_ecarts = (
            ecarts[colonnes_spatiales]
            .merge(qualifications, on=colonnes_spatiales,
                   how="left", validate="many_to_one")["categorie_ecart"]
        )

        if not categories_ecarts.isin(categories_spatiales[1:]).all():
            raise ValueError("Catégories spatiales manquantes ou invalides.")

        statuts.loc[ecarts.index] = categories_ecarts.to_numpy()

    return statuts.astype(type_statut_spatial)


# f. Contrôle qualité final intersources

def controler_harmonisation(datasets, datasets_origine, mapping_communes,
                             incoherences_spatiales, qualifications_ecarts_spatiaux):
    """Vérifie les 13 critères de qualité intersources."""

    codes_communes_reference = set(datasets["API Geo"]["code_insee"])
    controles_finaux = {}

    for nom, dataset in datasets.items():

        origine = datasets_origine[nom]
        dataset_mobile = nom != "API Geo"
        attendu = origine.copy()

        # Reconstruction des transformations autorisées

        if nom == "ANFR":
            attendu[colonnes_geographiques] = attendu[colonnes_geographiques].astype("string")
            attendu["code_insee"] = attendu["code_insee"].replace(mapping_arrondissements)

        if dataset_mobile:
            attendu["code_insee"] = attendu["code_insee"].replace(mapping_communes)

        colonnes_attendues = attendu.columns.tolist()
        types_attendus = attendu.dtypes.to_dict()

        if dataset_mobile:
            colonnes_attendues.append(colonne_statut)
            types_attendus[colonne_statut] = type_statut_spatial

        nombre_valeurs_infinies = np.isinf(
            dataset.select_dtypes(include="number").to_numpy(
                dtype="float64", na_value=np.nan
            )
        ).sum()

        cle = cles_metiers[nom]

        controles = {
            "Conformité des dimensions, structures et types":
                dataset.shape == (len(origine), len(colonnes_attendues))
                and dataset.columns.tolist() == colonnes_attendues
                and dataset.dtypes.to_dict() == types_attendus
                and nombre_valeurs_infinies == 0,

            "Intégrité des données et des transformations":
                dataset.drop(columns=[colonne_statut], errors="ignore").equals(attendu),

            "Intégrité des clés métiers":
                not dataset.duplicated(subset=cle).any()
                and dataset[cle].notna().all().all()
        }

        if dataset_mobile:

            statuts_attendus = construire_statuts(
                dataset, incoherences_spatiales[nom],
                qualifications_ecarts_spatiaux.get(nom)
            )

            statuts = dataset[colonne_statut]

            controles["Intégrité référentielle des codes INSEE"] = (
                dataset["code_insee"].isin(codes_communes_reference).all()
                and dataset["code_insee"].notna().all()
            )

            controles["Conformité du statut de cohérence spatiale"] = (
                isinstance(statuts.dtype, pd.CategoricalDtype)
                and statuts.cat.categories.tolist() == categories_spatiales
                and statuts.notna().all()
                and statuts.equals(statuts_attendus)
            )

        else:
            controles["Intégrité des données et des transformations"] &= (
                dataset.crs == origine.crs
            )

        controles_finaux.update({
            f"{nom} - {controle}": resultat
            for controle, resultat in controles.items()
        })

    controler(controles_finaux)

    journal.info("Contrôle qualité final intersources : %s/%s",
                 sum(controles_finaux.values()), len(controles_finaux))


# g.1. Export définitif des données harmonisées

def exporter(datasets, dossier_export):
    """Exporte les trois CSV et le GeoParquet."""

    dossier_export.mkdir(parents=True, exist_ok=True)

    fichiers_csv = {
        "anfr_site_clean.csv": datasets["ANFR"],
        "arcep_qos_clean.csv": datasets["ARCEP QoS"],
        "geo_communes_clean.csv": datasets["API Geo"].drop(columns="geometry")
    }

    gdf_geo_contours_final = datasets["API Geo"][["code_insee", "geometry"]].copy()

    # Vérification du marqueur réservé aux valeurs manquantes avant tout export

    for nom, dataset in fichiers_csv.items():

        nombre_marqueurs = dataset.select_dtypes(
            include=["string", "str", "object", "category"]
        ).eq("\\N").sum().sum()

        if nombre_marqueurs > 0:
            raise ValueError(f"Marqueur réservé déjà présent dans {nom}.")

    # Export CSV sans modification de la précision

    for nom, dataset in fichiers_csv.items():

        dataset.to_csv(
            dossier_export / nom, sep=";", encoding="utf-8",
            decimal=".", na_rep="\\N", index=False
        )

    gdf_geo_contours_final.to_parquet(
        dossier_export / "geo_contours_clean.parquet",
        compression="snappy", index=False
    )

    fichiers_exportes = {
        **fichiers_csv,
        "geo_contours_clean.parquet": gdf_geo_contours_final
    }

    for nom, dataset in fichiers_exportes.items():

        journal.info("%s - Dimensions : %s - Taille : %.2f Mo",
                     nom, dataset.shape,
                     (dossier_export / nom).stat().st_size / 10**6)

    return fichiers_csv, gdf_geo_contours_final


# g.2. Validation des fichiers exportés

def valider_exports(fichiers_csv, gdf_geo_contours_final, dossier_export):
    """Vérifie les 14 critères de qualité post-export."""

    controles_exports = {}

    # Relecture et validation des trois CSV

    for nom, dataset in fichiers_csv.items():

        types_lecture = {
            col: dtype if pd.api.types.is_numeric_dtype(dtype) else "string"
            for col, dtype in dataset.dtypes.items()
        }

        df_relu = pd.read_csv(
            dossier_export / nom, sep=";", encoding="utf-8",
            decimal=".", na_values="\\N", keep_default_na=False,
            dtype=types_lecture, float_precision="round_trip"
        )

        reference = dataset.reset_index(drop=True)

        controle_structure = (
            df_relu.shape == reference.shape
            and df_relu.columns.tolist() == reference.columns.tolist()
        )

        colonnes_non_conformes = []

        if controle_structure:

            for col in reference.columns:

                valeurs_origine = reference[col]
                valeurs_relues = df_relu[col]

                if pd.api.types.is_numeric_dtype(valeurs_origine.dtype):
                    concordance = valeurs_relues.equals(valeurs_origine)

                elif pd.api.types.is_datetime64_any_dtype(valeurs_origine.dtype):
                    concordance = pd.to_datetime(valeurs_relues).astype(
                        valeurs_origine.dtype
                    ).equals(valeurs_origine)

                else:
                    concordance = valeurs_relues.astype("string").equals(
                        valeurs_origine.astype("string")
                    )

                if not concordance:
                    colonnes_non_conformes.append(col)

        controles_exports.update({
            f"{nom} - Dimensions et structure":
                controle_structure,

            f"{nom} - Conservation des données et des libellés":
                controle_structure and not colonnes_non_conformes,

            f"{nom} - Conservation des valeurs manquantes":
                controle_structure and df_relu.isna().equals(reference.isna())
        })

        journal.info("%s - Colonnes non conformes : %s", nom, colonnes_non_conformes)

        if nom == "geo_communes_clean.csv":
            codes_communes_relus = df_relu.get("code_insee")

    # Relecture et validation du GeoParquet

    gdf_relu = gpd.read_parquet(dossier_export / "geo_contours_clean.parquet")
    reference = gdf_geo_contours_final.reset_index(drop=True)

    controle_structure = (
        gdf_relu.shape == reference.shape
        and gdf_relu.columns.tolist() == ["code_insee", "geometry"]
    )

    controles_exports.update({
        "GeoParquet - Dimensions et structure":
            controle_structure,

        "GeoParquet - Conservation des codes INSEE":
            controle_structure and gdf_relu["code_insee"].astype("string").equals(
                reference["code_insee"].astype("string")
            ),

        "GeoParquet - Conservation exacte des géométries":
            controle_structure and gdf_relu.geometry.geom_equals_exact(
                reference.geometry, tolerance=0
            ).all(),

        "GeoParquet - Conservation du CRS":
            gdf_relu.crs == reference.crs,

        "GeoParquet - Correspondance des codes INSEE avec le CSV communal":
            controle_structure and codes_communes_relus is not None
            and gdf_relu["code_insee"].astype("string").equals(
                codes_communes_relus.astype("string")
            )
    })

    controler(controles_exports)

    journal.info("Validation des fichiers exportés : %s/%s",
                 sum(controles_exports.values()), len(controles_exports))


# 3. Fonction principale d'harmonisation intersources

def harmoniser_intersources(df_anfr_site_clean, df_arcep_qos_clean,
                            gdf_contours_geo_clean,
                            chemin_reference=chemin_reference_geo,
                            dossier_export=dossier_processed):
    """Orchestre l'harmonisation, l'export et la validation finale."""

    journal.info("Début de l'harmonisation intersources.")

    try:

        # a. Initialisation et copies de travail

        datasets_origine = {
            "ANFR": df_anfr_site_clean,
            "ARCEP QoS": df_arcep_qos_clean,
            "API Geo": gdf_contours_geo_clean
        }

        datasets = {
            nom: dataset.copy()
            for nom, dataset in datasets_origine.items()
        }

        datasets_a_analyser = {
            "ANFR": datasets["ANFR"],
            "ARCEP QoS": datasets["ARCEP QoS"]
        }

        gdf_geo = datasets["API Geo"]

        # b. Compatibilité intersources

        codes_insee_geo, departements_geo = diagnostiquer(datasets)

        # c. Correspondances géographiques

        codes_a_analyser = analyser_correspondances(
            datasets_a_analyser, codes_insee_geo
        )

        # c-bis. Référentiel complémentaire

        df_reference_geo, champs_disponibles = charger_reference_geo(
            chemin_reference, codes_insee_geo, departements_geo
        )

        mapping_communes = construire_mapping_communes(
            df_reference_geo, champs_disponibles, codes_a_analyser, codes_insee_geo
        )

        # d. Harmonisation administrative

        harmoniser_codes(
            datasets_a_analyser, gdf_geo, codes_insee_geo, mapping_communes
        )

        # e. Contrôle et qualification spatiale

        contours_reference = gdf_geo.set_index("code_insee")["geometry"]

        incoherences_spatiales = controler_coherence_spatiale(
            datasets_a_analyser, contours_reference
        )

        qualifications_ecarts_spatiaux = qualifier_ecarts_spatiaux(
            incoherences_spatiales, datasets_origine, contours_reference, gdf_geo
        )

        for nom, dataset in datasets_a_analyser.items():

            dataset[colonne_statut] = construire_statuts(
                dataset, incoherences_spatiales[nom],
                qualifications_ecarts_spatiaux.get(nom)
            )

            journal.info("%s - Statuts spatiaux :\n%s",
                         nom, dataset[colonne_statut].value_counts(sort=False))

        # f. Contrôle qualité final obligatoire

        controler_harmonisation(
            datasets, datasets_origine, mapping_communes,
            incoherences_spatiales, qualifications_ecarts_spatiaux
        )

        # g. Export définitif et validation post-export

        dossier_export = Path(dossier_export)

        fichiers_csv, gdf_geo_contours_final = exporter(datasets, dossier_export)

        valider_exports(fichiers_csv, gdf_geo_contours_final, dossier_export)

        journal.info("Harmonisation intersources terminée avec succès.")

        return datasets["ANFR"], datasets["ARCEP QoS"], datasets["API Geo"]

    except Exception:
        journal.exception("Échec de l'harmonisation intersources.")
        raise


# 4. Exécution autonome du script

if __name__ == "__main__":

    from anfr_preparation import preparer_anfr
    from qos_preparation import preparer_qos
    from geo_preparation import preparer_geo

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%d/%m/%Y %H:%M:%S",
        force=True
    )

    df_anfr_site_clean = preparer_anfr()
    df_arcep_qos_clean = preparer_qos()
    gdf_contours_geo_clean = preparer_geo()

    (
        df_anfr_site_harmonise,
        df_arcep_qos_harmonise,
        gdf_contours_geo_harmonise
    ) = harmoniser_intersources(
        df_anfr_site_clean,
        df_arcep_qos_clean,
        gdf_contours_geo_clean
    )
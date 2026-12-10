# Préparation des données ANFR - Sites radiomobiles

import logging
import pandas as pd
from pathlib import Path


# 1. Configuration du journal et du chemin d'accès

journal = logging.getLogger(__name__)

racine_projet = Path(__file__).resolve().parents[1]
chemin_anfr_raw = racine_projet / "data" / "raw" / "fichier_site.csv"

statuts_valides = ["En service", "Techniquement opérationnel"]


# 2. Chargement des données brutes

def charger(chemin_anfr):
    """Charge les données ANFR en préservant les identifiants textuels."""

    df_anfr_site = pd.read_csv(
        chemin_anfr, sep=";",
        dtype={
            "code_insee": str, "com_cd_insee": str,
            "sta_nm_dpt": str, "adr_nm_cp": str,
            "sta_nm_anfr": str
        }
    )

    journal.info("ANFR - Dimensions initiales : %s", df_anfr_site.shape)
    return df_anfr_site


# 3. Fonction de validation des contrôles qualité

def controler(controles):
    """Journalise les contrôles et interrompt le traitement en cas d'échec."""

    for nom, resultat in controles.items():
        if resultat:
            journal.info("Contrôle OK : %s", nom)
        else:
            journal.error("Contrôle ÉCHOUÉ : %s", nom)

    if not all(controles.values()):
        raise ValueError("ANFR : un ou plusieurs contrôles qualité ont échoué.")


# a. Diagnostic initial et b. Analyse de la granularité

def diagnostiquer(df_anfr_site):
    """Vérifie la structure et les principales relations métiers."""

    journal.info("ANFR - Valeurs manquantes :\n%s", df_anfr_site.isna().sum())
    journal.info("ANFR - Répartition des statuts :\n%s", df_anfr_site["statut"].value_counts(dropna=False))

    cle_metier = ["sup_id", "sta_nm_anfr", "emr_lb_systeme"]

    controles = {
        "Clé métier initiale unique et complète":
            not df_anfr_site.duplicated(subset=cle_metier).any()
            and not df_anfr_site[cle_metier].isna().any().any(),

        "Un opérateur par station":
            (df_anfr_site.groupby("sta_nm_anfr")["adm_lb_nom"].nunique() == 1).all(),

        "Une localisation par support":
            (df_anfr_site.groupby("sup_id")["coordonnees"].nunique() == 1).all(),

        "Un code INSEE par support":
            (df_anfr_site.groupby("sup_id")["code_insee"].nunique() == 1).all(),

        "Concordance des codes INSEE":
            (df_anfr_site["code_insee"] == df_anfr_site["com_cd_insee"]).fillna(False).all(),

        "Date de mise à jour unique et renseignée":
            df_anfr_site["date_maj"].nunique() == 1
            and df_anfr_site["date_maj"].notna().all(),

        "Périmètre métropolitain":
            not df_anfr_site["sta_nm_dpt"].str.startswith(("97", "98"), na=False).any()
    }

    controler(controles)

    # Récupération dynamique de la date de mise à jour avant sa suppression
    date_maj_anfr = pd.Timestamp(df_anfr_site["date_maj"].iloc[0]).normalize()
    journal.info("ANFR - Date de mise à jour : %s", date_maj_anfr.date())

    return date_maj_anfr


# c. Nettoyage des données

def nettoyer(df_anfr_site):
    """Conserve les infrastructures opérationnelles et les colonnes utiles."""

    dimensions_initiales = df_anfr_site.shape

    # Filtrage des statuts opérationnels
    df_anfr_site_clean = df_anfr_site[
        df_anfr_site["statut"].isin(statuts_valides)
    ].copy()

    # Vérification des valeurs manquantes et des règles métiers
    colonnes_utiles = [
        "adm_lb_nom", "sup_id", "emr_lb_systeme", "emr_dt",
        "sta_nm_dpt", "code_insee", "generation",
        "sta_nm_anfr", "coordonnees", "statut", "adr_nm_cp"
    ]

    operateurs_valides = ["ORANGE", "SFR", "BOUYGUES TELECOM", "FREE MOBILE"]
    generations_valides = ["2G", "3G", "4G", "5G"]

    controles = {
        "Colonnes utiles complètes":
            not df_anfr_site_clean[colonnes_utiles].isna().any().any(),

        "Opérateurs valides":
            df_anfr_site_clean["adm_lb_nom"].isin(operateurs_valides).all(),

        "Générations valides":
            df_anfr_site_clean["generation"].isin(generations_valides).all(),

        "Format des codes INSEE":
            df_anfr_site_clean["code_insee"].str.fullmatch(r"(?:[0-9]{5}|2[AB][0-9]{3})", na=False).all()
    }

    controler(controles)

    # Suppression des colonnes inutiles, avec conservation temporaire de adr_nm_cp et coord
    colonnes_a_supprimer = [
        "id", "date_maj", "nat_id", "sup_nm_haut", "tpo_id",
        "adr_lb_lieu", "adr_lb_add1", "adr_lb_add2", "adr_lb_add3",
        "com_cd_insee", "list_azimut"
    ]

    df_anfr_site_clean = df_anfr_site_clean.drop(columns=colonnes_a_supprimer)

    journal.info("ANFR - Dimensions après nettoyage : %s", df_anfr_site_clean.shape)
    journal.info("ANFR - Lignes supprimées : %s", dimensions_initiales[0] - len(df_anfr_site_clean))
    journal.info("ANFR - Colonnes supprimées : %s", len(colonnes_a_supprimer))

    return df_anfr_site_clean


# d. Homogénéisation des données

def homogeneiser(df_anfr_site_clean, date_maj_anfr):
    """Standardise les noms, types et formats des données ANFR."""

    # Renommage des colonnes
    renommage_anfr = {
        "adm_lb_nom": "operateur",
        "sup_id": "id_support",
        "emr_lb_systeme": "techno_frequence",
        "emr_dt": "date_mise_service",
        "sta_nm_dpt": "code_departement",
        "sta_nm_anfr": "id_station_anfr",
        "adr_nm_cp": "code_postal",
        "statut": "statut_operationnel"
    }

    df_anfr_site_clean = df_anfr_site_clean.rename(columns=renommage_anfr)

    # Normalisation des codes postaux sur cinq caractères
    df_anfr_site_clean["code_postal"] = (
        df_anfr_site_clean["code_postal"].str.strip().str.zfill(5)
    )
    
    # Séparation des coordonnées géographiques
    df_anfr_site_clean[["latitude", "longitude"]] = (
        df_anfr_site_clean["coordonnees"].str.split(",", expand=True)
    )

    # Conversion des types
    df_anfr_site_clean["id_support"] = df_anfr_site_clean["id_support"].astype(str)

    df_anfr_site_clean["date_mise_service"] = pd.to_datetime(
        df_anfr_site_clean["date_mise_service"],
        format="%Y-%m-%d", errors="coerce"
    ).astype("datetime64[us]")

    for col in ["latitude", "longitude"]:
        df_anfr_site_clean[col] = pd.to_numeric(
            df_anfr_site_clean[col], errors="coerce"
        ).astype("float64")

    colonnes_categorielles = [
        "operateur", "techno_frequence", "generation", "statut_operationnel"
    ]

    for col in colonnes_categorielles:
        df_anfr_site_clean[col] = df_anfr_site_clean[col].astype("category")

    # Normalisation des codes départementaux sur deux caractères
    df_anfr_site_clean["code_departement"] = (
        df_anfr_site_clean["code_departement"].str.replace(r"^0(.{2})$", r"\1", regex=True)
    )

    # Contrôle des espaces superflus
    colonnes_a_verifier = [
        "operateur", "id_support", "techno_frequence",
        "code_departement", "code_insee", "generation",
        "id_station_anfr", "code_postal", "statut_operationnel"
    ]

    controles_espaces = []

    for col in colonnes_a_verifier:
        serie = df_anfr_site_clean[col].astype("string")
        controles_espaces.append((serie == serie.str.strip()).fillna(False).all())

    # Vérification de l'équivalence des coordonnées DD et DMS
    coord_dms = df_anfr_site_clean["coord"].str.extract(
        r"(\d+)°(\d+)'([\d.]+)''([NS])\s+"
        r"(\d+)°(\d+)'([\d.]+)''([EW])"
    )

    latitude_dms = (
        coord_dms[0].astype(float)
        + coord_dms[1].astype(float) / 60
        + coord_dms[2].astype(float) / 3600
    ) * coord_dms[3].map({"N": 1, "S": -1})

    longitude_dms = (
        coord_dms[4].astype(float)
        + coord_dms[5].astype(float) / 60
        + coord_dms[6].astype(float) / 3600
    ) * coord_dms[7].map({"E": 1, "W": -1})

    tolerance = 0.00015

    coord_equivalentes = (
        ((df_anfr_site_clean["latitude"] - latitude_dms).abs() <= tolerance)
        &
        ((df_anfr_site_clean["longitude"] - longitude_dms).abs() <= tolerance)
    )

    # Contrôles de validité après homogénéisation
    controles = {
        "Absence d'espaces superflus":
            all(controles_espaces),

        "Dates de mise en service valides":
            df_anfr_site_clean["date_mise_service"].notna().all(),

        "Dates non postérieures à la mise à jour ANFR":
            (df_anfr_site_clean["date_mise_service"] <= date_maj_anfr).all(),

        "Latitudes et longitudes valides":
            df_anfr_site_clean["latitude"].between(41, 52).all()
            and df_anfr_site_clean["longitude"].between(-6, 10).all(),

        "Format des codes départementaux":
            df_anfr_site_clean["code_departement"].str.fullmatch(r"(?:[0-9]{2}|2[AB])", na=False).all(),

        "Cohérence département / commune":
            (df_anfr_site_clean["code_insee"].str[:2] == df_anfr_site_clean["code_departement"]).fillna(False).all(),

        "Équivalence des coordonnées DD et DMS":
            coord_equivalentes.fillna(False).all()
    }

    controler(controles)

    # Suppression des colonnes de coordonnées devenues redondantes
    df_anfr_site_clean = df_anfr_site_clean.drop(columns=["coord", "coordonnees"])

    journal.info("ANFR - Dimensions après homogénéisation : %s", df_anfr_site_clean.shape)

    return df_anfr_site_clean


# e. Doublons métiers et f. Contrôle qualité final

def controler_anfr(df_anfr_site_clean, nb_lignes_attendu):
    """Vérifie les cinq critères de qualité définis dans le notebook."""

    cle_metier = ["id_support", "id_station_anfr", "techno_frequence"]

    types_cibles = {
        "operateur": "category",
        "id_support": "str",
        "techno_frequence": "category",
        "date_mise_service": "datetime64[us]",
        "code_departement": "str",
        "code_insee": "str",
        "generation": "category",
        "id_station_anfr": "str",
        "code_postal": "str",
        "statut_operationnel": "category",
        "latitude": "float64",
        "longitude": "float64"
    }

    # Correspondance entre technologies et générations
    mapping_generation = {
        "GSM": "2G", "UMTS": "3G", "LTE": "4G", "5G NR": "5G"
    }

    generation_attendue = (
        df_anfr_site_clean["techno_frequence"]
        .str.extract(r"^(GSM|UMTS|LTE|5G NR)", expand=False)
        .map(mapping_generation)
    )

    # Les cinq catégories de contrôles qualité finaux
    controles = {
        "Volume : dimensions et structure conformes":
            nb_lignes_attendu > 0
            and df_anfr_site_clean.shape == (nb_lignes_attendu, len(types_cibles))
            and list(df_anfr_site_clean.columns) == list(types_cibles),

        "Unicité : absence de doublons métiers":
            not df_anfr_site_clean.duplicated(subset=cle_metier).any(),

        "Complétude : absence de valeurs manquantes":
            not df_anfr_site_clean.isna().any().any(),

        "Types : conformité aux types cibles":
            all(
                col in df_anfr_site_clean.columns
                and str(df_anfr_site_clean[col].dtype) == type_cible
                for col, type_cible in types_cibles.items()
            ),

        "Cohérence : correspondance technologie / génération":
            (generation_attendue == df_anfr_site_clean["generation"]).fillna(False).all(),

        "Cohérence : codes postaux sur cinq chiffres":
            df_anfr_site_clean["code_postal"].str.fullmatch(r"[0-9]{5}", na=False).all()
        
    }

    controler(controles)

    journal.info("ANFR - Contrôle qualité final : %s/%s", sum(controles.values()), len(controles))


# 4. Fonction principale de préparation ANFR

def preparer_anfr(chemin_anfr=chemin_anfr_raw):
    """Orchestre la préparation et retourne le DataFrame validé."""

    journal.info("Début de la préparation ANFR.")

    try:
        df_anfr_site = charger(chemin_anfr)
        date_maj_anfr = diagnostiquer(df_anfr_site)

        # Calcul dynamique du volume attendu avant nettoyage
        nb_lignes_attendu = int(df_anfr_site["statut"].isin(statuts_valides).sum())

        df_anfr_site_clean = nettoyer(df_anfr_site)
        df_anfr_site_clean = homogeneiser(df_anfr_site_clean, date_maj_anfr)

        controler_anfr(df_anfr_site_clean, nb_lignes_attendu)

        journal.info("Préparation ANFR terminée. Dimensions : %s", df_anfr_site_clean.shape)

        return df_anfr_site_clean

    except Exception:
        journal.exception("Échec de la préparation ANFR.")
        raise


# 5. Exécution autonome du script

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%d/%m/%Y %H:%M:%S",
        force=True
    )

    df_anfr_site_clean = preparer_anfr()
# Préparation des données ARCEP - Mesures de qualité de service

import logging
import pandas as pd
from pathlib import Path


# 1. Configuration du journal et du chemin d'accès

journal = logging.getLogger(__name__)

racine_projet = Path(__file__).resolve().parents[1]
chemin_qos_raw = racine_projet / "data" / "raw" / "arcep_qos.csv"

# Paramètres de référence de la campagne ARCEP
annee_campagne = 2026
mois_debut_campagne = 5
mois_fin_campagne = 8

# Définition des types cibles
types_attendus = {
    "debit_dl": "float64",
    "debit_ul": "float64",
    "date_mesure": "datetime64[us]",
    "heure_mesure": "object",
    "code_insee": "string",
    "code_departement": "string",
    "latitude": "float64",
    "longitude": "float64",
    "mcc": "string",
    "mnc": "string",
    "operateur": "category",
    "protocole": "category",
    "rsrp": "float64",
    "rsrq": "float64",
    "situation": "category",
    "zone": "category"
}


# 2. Chargement des données brutes

def charger(chemin_qos):
    """Charge les mesures ARCEP QoS en préservant les codes géographiques."""

    df_arcep_qos = pd.read_csv(
        chemin_qos, sep=";",
        dtype={"insee_com": str, "insee_dep": str}
    )

    journal.info("QoS - Dimensions initiales : %s", df_arcep_qos.shape)

    return df_arcep_qos


# 3. Fonction de validation des contrôles qualité

def controler(controles):
    """Journalise les contrôles et interrompt le traitement en cas d'échec."""

    for nom, resultat in controles.items():
        if resultat:
            journal.info("Contrôle OK : %s", nom)
        else:
            journal.error("Contrôle ÉCHOUÉ : %s", nom)

    if not all(controles.values()):
        raise ValueError("QoS : un ou plusieurs contrôles qualité ont échoué.")


# a. Diagnostic initial et b. Analyse de la granularité

def diagnostiquer(df_arcep_qos):
    """Vérifie la granularité et les principales règles métiers."""

    # Diagnostic synthétique des colonnes non entièrement vides
    colonnes_non_vides = df_arcep_qos.columns[
        ~df_arcep_qos.isna().all()
    ]

    journal.info(
        "QoS - Valeurs manquantes :\n%s",
        df_arcep_qos[colonnes_non_vides].isna().sum()
    )

    journal.info(
        "QoS - Répartition des protocoles :\n%s",
        df_arcep_qos["protocole"].value_counts(dropna=False)
    )

    # Définition de la clé métier initiale
    cle_metier_qos = [
        "operator", "protocole", "date_start", "hour_start",
        "latitude_start", "longitude_start"
    ]

    # Référentiels des modalités autorisées
    operateurs_valides = ["Orange", "SFR", "Free", "Bouygues"]

    protocoles_valides = [
        "DOWNLOAD", "UPLOAD", "WEB", "STREAM", "LATENCY"
    ]

    zones_valides = [
        "zones rurales", "zones intermediaires",
        "zones denses", "zones touristiques"
    ]

    situations_valides = ["INDOOR", "OUTDOOR", "INCAR"]

    departements_metropole = [
        str(i).zfill(2) for i in range(1, 96) if i != 20
    ] + ["2A", "2B"]

    controles = {
        "Clé métier initiale unique et complète":
            not df_arcep_qos.duplicated(subset=cle_metier_qos).any()
            and df_arcep_qos[cle_metier_qos].notna().all().all(),

        "Opérateurs valides":
            df_arcep_qos["operator"].isin(operateurs_valides).all(),

        "Protocoles valides":
            df_arcep_qos["protocole"].isin(protocoles_valides).all(),

        "Zones valides":
            df_arcep_qos["zone"].isin(zones_valides).all(),

        "Situations valides":
            df_arcep_qos["situation"].isin(situations_valides).all(),

        "Périmètre métropolitain":
            df_arcep_qos["insee_dep"].isin(departements_metropole).all(),

        "Format des codes géographiques":
            df_arcep_qos["insee_com"].str.fullmatch(
                r"(?:[0-9]{2}|2[AB])[0-9]{3}", na=False
            ).all()
            and df_arcep_qos["insee_dep"].str.fullmatch(
                r"(?:[0-9]{2}|2[AB])", na=False
            ).all(),

        "Cohérence commune / département":
            (df_arcep_qos["insee_com"].str[:2] ==
             df_arcep_qos["insee_dep"]).fillna(False).all()
    }

    controler(controles)

    # Analyse synthétique des écarts opérateur / MCC / MNC
    mapping_mnc = {
        "Orange": [1, 2],
        "SFR": [8, 10, 13],
        "Free": [15, 16],
        "Bouygues": [20, 88]
    }

    masque_conformite_mnc = df_arcep_qos["operator"].isin([])

    for operateur, liste_mnc in mapping_mnc.items():
        masque_conformite_mnc = masque_conformite_mnc | (
            (df_arcep_qos["operator"] == operateur)
            & df_arcep_qos["mnc_start"].isin(liste_mnc)
        )

    masque_incoherences = (
        (df_arcep_qos["mcc_start"] != 208)
        | ~masque_conformite_mnc
    )

    # Contrôle informatif : les écarts MCC/MNC ne justifient pas la suppression des mesures
    journal.info("QoS - Nombre d'écarts MCC/MNC : %s", masque_incoherences.sum())


# c. Nettoyage des données

def nettoyer(df_arcep_qos):
    """Supprime les colonnes inutiles et traite les couples MCC/MNC 0/0."""

    dimensions_avant = df_arcep_qos.shape

    # Identification des couples MCC/MNC égaux à 0/0
    masque_mcc_mnc_zero = (
        (df_arcep_qos["mcc_start"] == 0)
        & (df_arcep_qos["mnc_start"] == 0)
    )

    nombre_couples_zero = masque_mcc_mnc_zero.sum()

    # Calcul dynamique des valeurs manquantes attendues avant transformation
    valeurs_manquantes_attendues = pd.Series(
        0, index=list(types_attendus), dtype="int64"
    )

    valeurs_manquantes_attendues["debit_dl"] = df_arcep_qos["bitrate_dl"].isna().sum()
    valeurs_manquantes_attendues["debit_ul"] = df_arcep_qos["bitrate_ul"].isna().sum()
    valeurs_manquantes_attendues["rsrp"] = df_arcep_qos["rsrp"].isna().sum()
    valeurs_manquantes_attendues["rsrq"] = df_arcep_qos["rsrq"].isna().sum()

    valeurs_manquantes_attendues["mcc"] = (
        df_arcep_qos["mcc_start"].isna().sum() + nombre_couples_zero
    )

    valeurs_manquantes_attendues["mnc"] = (
        df_arcep_qos["mnc_start"].isna().sum() + nombre_couples_zero
    )

    # Suppression des colonnes entièrement vides
    colonnes_vides = df_arcep_qos.columns[
        df_arcep_qos.isna().all()
    ].tolist()

    # Suppression des colonnes non pertinentes pour le projet
    colonnes_a_supprimer = [
        "zone_name", "techno_start", "territory", "rscp",
        "operating_system", "operating_system_version", "terminal",
        "acess_duration", "latency_result",
        "loaded_in_less_10_secondes", "loaded_in_less_5_secondes",
        "quality_correct", "quality_perfect",
        "transfert_file_size", "url"
    ]

    # Regroupement des colonnes à supprimer sans doublons
    colonnes_a_supprimer = list(set(colonnes_vides + colonnes_a_supprimer))

    df_arcep_qos_clean = df_arcep_qos.drop(
        columns=colonnes_a_supprimer, errors="ignore"
    )

    # Conversion des identifiants réseau en entiers acceptant les valeurs manquantes
    df_arcep_qos_clean[["mcc_start", "mnc_start"]] = (
        df_arcep_qos_clean[["mcc_start", "mnc_start"]].astype("Int64")
    )

    # Remplacement des couples 0/0 sans suppression des mesures associées
    df_arcep_qos_clean.loc[
        masque_mcc_mnc_zero, ["mcc_start", "mnc_start"]
    ] = pd.NA

    # Vérification du traitement des couples 0/0
    controler({
        "Absence de couples MCC/MNC 0/0 résiduels":
            not (
                (df_arcep_qos_clean["mcc_start"] == 0)
                & (df_arcep_qos_clean["mnc_start"] == 0)
            ).any()
    })

    journal.info("QoS - Colonnes entièrement vides : %s", len(colonnes_vides))
    journal.info("QoS - Couples MCC/MNC 0/0 traités : %s", nombre_couples_zero)
    journal.info("QoS - Dimensions après nettoyage : %s", df_arcep_qos_clean.shape)
    journal.info("QoS - Lignes supprimées : %s", dimensions_avant[0] - len(df_arcep_qos_clean))
    journal.info("QoS - Colonnes supprimées : %s", dimensions_avant[1] - df_arcep_qos_clean.shape[1])

    return df_arcep_qos_clean, valeurs_manquantes_attendues


# d. Homogénéisation des données

def homogeneiser(df_arcep_qos_clean):
    """Standardise les noms, libellés, types et formats des données QoS."""

    # Renommage des colonnes
    mapping_colonnes_qos = {
        "operator": "operateur",
        "insee_com": "code_insee",
        "insee_dep": "code_departement",
        "date_start": "date_mesure",
        "hour_start": "heure_mesure",
        "latitude_start": "latitude",
        "longitude_start": "longitude",
        "mcc_start": "mcc",
        "mnc_start": "mnc",
        "bitrate_dl": "debit_dl",
        "bitrate_ul": "debit_ul"
    }

    df_arcep_qos_clean = df_arcep_qos_clean.rename(columns=mapping_colonnes_qos)

    # Standardisation des libellés des opérateurs
    mapping_operateurs = {
        "Bouygues": "BOUYGUES TELECOM",
        "SFR": "SFR",
        "Free": "FREE MOBILE",
        "Orange": "ORANGE"
    }

    df_arcep_qos_clean["operateur"] = (
        df_arcep_qos_clean["operateur"].replace(mapping_operateurs)
    )

    # Standardisation des catégories de zones
    mapping_zones = {
        "zones rurales": "RURALE",
        "zones intermediaires": "INTERMEDIAIRE",
        "zones denses": "DENSE",
        "zones touristiques": "TOURISTIQUE"
    }

    df_arcep_qos_clean["zone"] = (
        df_arcep_qos_clean["zone"].replace(mapping_zones)
    )

    # Conversion des variables catégorielles
    colonnes_categorielles = [
        "operateur", "protocole", "situation", "zone"
    ]

    df_arcep_qos_clean[colonnes_categorielles] = (
        df_arcep_qos_clean[colonnes_categorielles].astype("category")
    )

    # Standardisation des codes géographiques et des identifiants réseau
    longueurs_codes = {
        "code_insee": 5,
        "code_departement": 2,
        "mcc": 3,
        "mnc": 2
    }

    for col, longueur in longueurs_codes.items():
        df_arcep_qos_clean[col] = (
            df_arcep_qos_clean[col].astype("string").str.zfill(longueur)
        )

    # Conversion des variables temporelles
    df_arcep_qos_clean["date_mesure"] = pd.to_datetime(
        df_arcep_qos_clean["date_mesure"],
        dayfirst=True, errors="raise"
    ).astype("datetime64[us]")

    df_arcep_qos_clean["heure_mesure"] = pd.to_datetime(
        df_arcep_qos_clean["heure_mesure"],
        format="%H:%M:%S", errors="raise"
    ).dt.time

    # Standardisation des types numériques sans modification de la précision
    colonnes_numeriques = [
        "latitude", "longitude", "debit_dl", "debit_ul", "rsrp", "rsrq"
    ]

    df_arcep_qos_clean[colonnes_numeriques] = (
        df_arcep_qos_clean[colonnes_numeriques].astype("float64")
    )

    # Contrôle de validité des dates, heures et coordonnées géographiques
    dates_mesures = df_arcep_qos_clean["date_mesure"]

    controles = {
        "Dates et heures valides":
            dates_mesures.notna().all()
            and df_arcep_qos_clean["heure_mesure"].notna().all(),

        "Période de campagne conforme":
            (dates_mesures.dt.year == annee_campagne).all()
            and dates_mesures.dt.month.between(
                mois_debut_campagne, mois_fin_campagne
            ).all(),

        "Latitudes et longitudes valides":
            df_arcep_qos_clean["latitude"].between(41, 52).all()
            and df_arcep_qos_clean["longitude"].between(-6, 10).all()
    }

    controler(controles)

    journal.info("QoS - Date minimale observée : %s", dates_mesures.min())
    journal.info("QoS - Date maximale observée : %s", dates_mesures.max())
    journal.info("QoS - Dimensions après homogénéisation : %s", df_arcep_qos_clean.shape)

    return df_arcep_qos_clean


# e. Doublons métiers et f. Contrôle qualité final

def controler_qos(df_arcep_qos_clean, nb_lignes_attendu, valeurs_manquantes_attendues):
    """Vérifie les cinq critères de qualité définis dans le notebook."""

    cle_metier_qos = [
        "operateur", "protocole", "date_mesure",
        "heure_mesure", "latitude", "longitude"
    ]

    # Contrôle des types et des formats des codes
    controle_types = (
        df_arcep_qos_clean.dtypes.astype(str).to_dict() == types_attendus
    )

    controle_formats = (
        df_arcep_qos_clean["code_insee"].str.fullmatch(
            r"(?:[0-9]{2}|2[AB])[0-9]{3}", na=False
        ).all()
        and df_arcep_qos_clean["code_departement"].str.fullmatch(
            r"(?:[0-9]{2}|2[AB])", na=False
        ).all()
        and df_arcep_qos_clean["mcc"].dropna().str.fullmatch(r"[0-9]{3}").all()
        and df_arcep_qos_clean["mnc"].dropna().str.fullmatch(r"[0-9]{2}").all()
    )

    # Contrôle des valeurs manquantes
    controle_valeurs_manquantes = (
        df_arcep_qos_clean.isna().sum().equals(valeurs_manquantes_attendues)
    )

    # Contrôle des débits : conservation des valeurs égales à zéro
    controle_debits = (
        (df_arcep_qos_clean["debit_dl"].dropna() >= 0).all()
        and (df_arcep_qos_clean["debit_ul"].dropna() >= 0).all()
    )

    # Cohérence entre les débits et les protocoles
    controle_debit_protocole = (
        (df_arcep_qos_clean["debit_dl"].notna() ==
         (df_arcep_qos_clean["protocole"] == "DOWNLOAD")).all()
        and
        (df_arcep_qos_clean["debit_ul"].notna() ==
         (df_arcep_qos_clean["protocole"] == "UPLOAD")).all()
    )

    # Respect des bornes de contrôle de plausibilité radio validées
    controle_radio = (
        df_arcep_qos_clean["rsrp"].dropna().between(-156, -31).all()
        and df_arcep_qos_clean["rsrq"].dropna().between(-43, 20).all()
    )

    # Les cinq contrôles qualité finaux
    controles_qualite = {
        "Dimensions et structure":
            nb_lignes_attendu > 0
            and df_arcep_qos_clean.shape == (nb_lignes_attendu, len(types_attendus))
            and list(df_arcep_qos_clean.columns) == list(types_attendus),

        "Types et formats":
            controle_types and controle_formats,

        "Unicité et complétude de la clé métier":
            not df_arcep_qos_clean.duplicated(subset=cle_metier_qos).any()
            and df_arcep_qos_clean[cle_metier_qos].notna().all().all(),

        "Valeurs manquantes":
            controle_valeurs_manquantes,

        "Validité des KPI QoS et radio":
            controle_debits and controle_debit_protocole and controle_radio
    }

    journal.info("QoS - Valeurs manquantes finales :\n%s", df_arcep_qos_clean.isna().sum())
    journal.info("QoS - Débits DL égaux à zéro : %s", (df_arcep_qos_clean["debit_dl"] == 0).sum())
    journal.info("QoS - Débits UL égaux à zéro : %s", (df_arcep_qos_clean["debit_ul"] == 0).sum())

    controler(controles_qualite)

    journal.info(
        "QoS - Contrôle qualité final : %s/%s",
        sum(controles_qualite.values()), len(controles_qualite)
    )


# 4. Fonction principale de préparation ARCEP QoS

def preparer_qos(chemin_qos=chemin_qos_raw):
    """Orchestre la préparation et retourne le DataFrame validé."""

    journal.info("Début de la préparation ARCEP QoS.")

    try:
        df_arcep_qos = charger(chemin_qos)
        diagnostiquer(df_arcep_qos)

        # Calcul dynamique du volume attendu avant nettoyage
        nb_lignes_attendu = len(df_arcep_qos)

        df_arcep_qos_clean, valeurs_manquantes_attendues = nettoyer(df_arcep_qos)

        df_arcep_qos_clean = homogeneiser(df_arcep_qos_clean)

        controler_qos(
            df_arcep_qos_clean, nb_lignes_attendu, valeurs_manquantes_attendues
        )

        journal.info(
            "Préparation ARCEP QoS terminée. Dimensions : %s",
            df_arcep_qos_clean.shape
        )

        return df_arcep_qos_clean

    except Exception:
        journal.exception("Échec de la préparation ARCEP QoS.")
        raise


# 5. Exécution autonome du script

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%d/%m/%Y %H:%M:%S",
        force=True
    )

    df_arcep_qos_clean = preparer_qos()